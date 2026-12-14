"""Núcleo do DocViva: encontra drift entre a documentação e o disco.

Sem rede: links externos são apenas listados, nunca buscados.
Só biblioteca padrão do Python 3.12.
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlsplit

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    ".tox", ".mypy_cache", ".pytest_cache", "vendor", "dist", "build",
    ".next", ".idea", ".vscode",
}

KNOWN_EXTS = {
    "md", "markdown", "py", "js", "mjs", "cjs", "ts", "tsx", "jsx", "json",
    "toml", "yaml", "yml", "sh", "bash", "zsh", "txt", "cfg", "ini", "env",
    "example", "sample", "lock", "html", "css", "svg", "png", "gif", "jpg",
    "jpeg", "webp", "csv", "sql", "rs", "go", "java", "c", "h", "cpp",
    "hpp", "rb", "php", "xml", "gradle", "properties", "conf", "service",
    "dockerfile", "mk", "cmake", "ipynb", "pdf", "zip", "tar", "gz",
}

KIND_LABELS = {
    "link": "link local quebrado",
    "ancora": "âncora quebrada",
    "caminho": "caminho citado inexistente",
    "comando": "comando sem alvo",
}
KIND_ORDER = ["link", "ancora", "caminho", "comando"]


@dataclass
class Finding:
    kind: str
    file: str
    line: int
    target: str
    detail: str
    suggestion: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        data["label"] = KIND_LABELS.get(self.kind, self.kind)
        return data


@dataclass
class ExternalLink:
    file: str
    line: int
    url: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ScanResult:
    root: str
    files: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    external: list[ExternalLink] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "files": self.files,
            "findings": [f.to_dict() for f in self.findings],
            "external": [e.to_dict() for e in self.external],
            "stats": self.stats,
        }


# ---------------------------------------------------------------- âncoras

def slugify(text: str) -> str:
    """Âncora no estilo do GitHub: minúsculas, sem pontuação, hífens."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "").strip().lower()
    out = []
    for ch in text:
        if ch.isalnum() or ch in "_-":
            out.append(ch)
        elif ch.isspace():
            out.append("-")
        # pontuação some, como no GitHub
    return "".join(out).strip("-")


def headings_of(text: str) -> list[tuple[int, str, str]]:
    """(linha, título, âncora) de cada título, com sufixo -1, -2… p/ repetidos."""
    found: list[tuple[int, str, str]] = []
    seen: dict[str, int] = {}
    in_fence = False
    lines = text.splitlines()
    for i, raw in enumerate(lines, start=1):
        if re.match(r"^\s*(```|~~~)", raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        title = None
        m = re.match(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$", raw)
        if m:
            title = m.group(1)
        elif i > 1 and re.match(r"^\s*(=+|-+)\s*$", raw) and lines[i - 2].strip():
            prev = lines[i - 2].strip()
            if not prev.startswith(("#", "-", "*", ">", "|")):
                title = prev
                i_title = i - 1
                _add_heading(found, seen, i_title, title)
                continue
        if title is not None:
            _add_heading(found, seen, i, title)
    return found


def _add_heading(found, seen, line, title):
    explicit = re.search(r"\{#([A-Za-z0-9_-]+)\}\s*$", title)
    if explicit:
        anchor = explicit.group(1)
        title = title[: explicit.start()].strip()
    else:
        anchor = slugify(title)
    if not anchor:
        return
    count = seen.get(anchor, 0)
    seen[anchor] = count + 1
    if count:
        anchor = f"{anchor}-{count}"
    found.append((line, title, anchor))


def anchors_of(text: str) -> set[str]:
    return {anchor for _, _, anchor in headings_of(text)}


# ---------------------------------------------------------------- alvos

def _make_targets(folder: Path) -> set[str] | None:
    for name in ("Makefile", "makefile", "GNUmakefile"):
        mk = folder / name
        if mk.is_file():
            targets: set[str] = set()
            for line in mk.read_text(encoding="utf-8", errors="replace").splitlines():
                phony = re.match(r"^\.PHONY\s*:\s*(.+)$", line)
                if phony:
                    targets.update(phony.group(1).split())
                    continue
                m = re.match(r"^([A-Za-z0-9_][A-Za-z0-9_.-]*)\s*:(?!=)", line)
                if m and "%" not in m.group(1):
                    targets.add(m.group(1))
            return targets
    return None


def _npm_scripts(folder: Path) -> set[str] | None:
    pkg = folder / "package.json"
    if not pkg.is_file():
        return None
    try:
        data = json.loads(pkg.read_text(encoding="utf-8", errors="replace"))
    except (ValueError, OSError):
        return set()
    scripts = data.get("scripts") if isinstance(data, dict) else None
    return set(scripts) if isinstance(scripts, dict) else set()


def _module_exists(root: Path, md_dir: Path, module: str) -> bool:
    rel = Path(*module.split("."))
    for base in (root, root / "src", md_dir, md_dir / "src"):
        if (base / rel.with_suffix(".py")).is_file():
            return True
        if (base / rel / "__init__.py").is_file():
            return True
    return False


# ---------------------------------------------------------------- caminhos

_TOKEN_SPLIT = re.compile(r"[\s;|&()\[\]{}<>\"'`,]+")
_PATH_CHARS = re.compile(r"^[\w.@~+-]+(?:/[\w.@~+-]+)*/?$")


def _is_path_candidate(token: str) -> bool:
    if not token or len(token) > 240:
        return False
    if any(c in token for c in "*?${}<>|\\") or "://" in token:
        return False
    if token.startswith(("/", "-", "#", "@", "~")):
        return False  # absoluto do sistema, flag, âncora, escopo npm, home
    if "=" in token or ":" in token.rstrip("/"):
        return False
    if not _PATH_CHARS.match(token):
        return False
    if token.startswith(("./", "../")):
        return len(token) > 2
    if "/" in token:
        first = token.split("/", 1)[0]
        # domínio citado sem esquema (github.com/usuario/repo) não é caminho
        if "." in first and first.rsplit(".", 1)[-1] not in KNOWN_EXTS \
                and not first.startswith("."):
            return False
        return True
    if "." in token:
        stem, _, ext = token.rpartition(".")
        return bool(stem) and ext.lower() in KNOWN_EXTS
    return token in {"Makefile", "Dockerfile", "LICENSE", "CHANGELOG"}


def path_candidates(code: str) -> list[str]:
    out = []
    for raw in _TOKEN_SPLIT.split(code):
        token = raw.strip().rstrip(".:,")
        # remove pontuação de fim de frase sem comer o ponto de .env.example
        if token.endswith(".") and not token.endswith(".."):
            token = token[:-1]
        if _is_path_candidate(token):
            out.append(token)
    return out


# ---------------------------------------------------------------- comandos

_PKG_BUILTINS = {
    "install", "add", "remove", "ci", "init", "publish", "link", "exec",
    "dlx", "create", "update", "upgrade", "outdated", "audit", "pack",
    "version", "help", "list", "ls", "info", "view", "config", "cache",
    "login", "logout", "whoami", "root", "prefix", "bin", "doctor",
}


def commands_in(code: str) -> list[tuple[str, str]]:
    """(tipo, alvo): make/npm/yarn/pnpm/bun/python -m citados no código."""
    out: list[tuple[str, str]] = []
    for m in re.finditer(r"(?<![\w.-])make\b((?:\s+(?:-[A-Za-z0-9]+|[A-Za-z0-9_][\w./-]*|[\w.-]+=[^\s]+))*)", code):
        tokens = m.group(1).split()
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok in {"-C", "-f", "--directory", "--file"} or (
                    tok == "-j" and i + 1 < len(tokens)
                    and tokens[i + 1].isdigit()):
                i += 2  # a flag consome o argumento seguinte
                continue
            if not tok.startswith("-") and "=" not in tok \
                    and "/" not in tok and not tok.isdigit():
                out.append(("make", tok))
            i += 1
    for tool in ("npm", "yarn", "pnpm", "bun"):
        for m in re.finditer(rf"(?<![\w.-]){tool}\s+(?:run\s+)?([A-Za-z0-9_][\w:.-]*)", code):
            name = m.group(1)
            if name in _PKG_BUILTINS:
                continue
            if tool == "npm" and "run" not in m.group(0) and name not in {"test", "start"}:
                continue  # `npm <coisa>` sem run não é script, salvo test/start
            out.append((tool, name))
    for m in re.finditer(r"(?<![\w.-])python3?\s+-m\s+([A-Za-z_][\w.]*)", code):
        out.append(("python-m", m.group(1)))
    return out


# ---------------------------------------------------------------- varredura

_LINK_RE = re.compile(r"(!?)\[[^\]]*\]\(([^)]+)\)")
_REFDEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(\S+)")
_AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+)>")
_CODESPAN_RE = re.compile(r"(`+)(.+?)\1")


def _link_target(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("<") and ">" in raw:
        return raw[1: raw.index(">")]
    return raw.split()[0] if raw.split() else ""


def _is_external(target: str) -> bool:
    scheme = urlsplit(target).scheme.lower()
    return scheme in {"http", "https", "mailto", "ftp", "tel"} or target.startswith("//")


def _all_files(root: Path) -> list[str]:
    names = []
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.is_file():
            names.append(path.relative_to(root).as_posix())
    return names


def _suggest(target: str, known_files: list[str]) -> str:
    base = Path(target).name
    by_base = {Path(f).name: f for f in known_files}
    close = difflib.get_close_matches(base, list(by_base), n=1, cutoff=0.55)
    if close:
        return by_base[close[0]]
    close = difflib.get_close_matches(target, known_files, n=1, cutoff=0.6)
    if close and difflib.SequenceMatcher(
            None, base, Path(close[0]).name).ratio() > 0.55:
        return close[0]
    return ""


def scan(root: Path | str) -> ScanResult:
    root = Path(root).expanduser().resolve()
    result = ScanResult(root=str(root))
    stats = {
        "arquivos_md": 0, "titulos": 0,
        "links_locais_ok": 0, "links_quebrados": 0,
        "ancoras_ok": 0, "ancoras_quebradas": 0,
        "caminhos_ok": 0, "caminhos_inexistentes": 0,
        "comandos_ok": 0, "comandos_sem_alvo": 0,
        "externos_listados": 0, "total_achados": 0,
    }
    md_files = [
        p for p in sorted(root.rglob("*.md"))
        if not any(part in SKIP_DIRS for part in p.relative_to(root).parts)
    ] + [
        p for p in sorted(root.rglob("*.markdown"))
        if not any(part in SKIP_DIRS for part in p.relative_to(root).parts)
    ]
    md_files = sorted(set(md_files))
    known_files = _all_files(root)
    anchors_cache: dict[Path, set[str]] = {}

    def anchors_for(path: Path) -> set[str]:
        if path not in anchors_cache:
            try:
                anchors_cache[path] = anchors_of(
                    path.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                anchors_cache[path] = set()
        return anchors_cache[path]

    seen_findings: set[tuple] = set()

    def add(kind, rel, line, target, detail, suggestion=""):
        key = (kind, rel, line, target)
        if key in seen_findings:
            return
        seen_findings.add(key)
        result.findings.append(Finding(kind, rel, line, target, detail, suggestion))

    for md in md_files:
        rel = md.relative_to(root).as_posix()
        result.files.append(rel)
        text = md.read_text(encoding="utf-8", errors="replace")
        own_anchors = anchors_for(md)
        stats["titulos"] += len(headings_of(text))
        in_fence = False

        def check_path(token, line, origin):
            clean = unquote(token.split("#", 1)[0])
            if not clean:
                return
            if (md.parent / clean).exists() or (root / clean).exists():
                stats["caminhos_ok"] += 1
            else:
                stats["caminhos_inexistentes"] += 1
                add("caminho", rel, line, token,
                    f"{origin} cita um caminho que não existe no disco",
                    _suggest(clean, known_files))

        def check_command(tool, name, line):
            if tool == "make":
                targets = _make_targets(md.parent)
                if targets is None:
                    targets = _make_targets(root)
                if targets is None:
                    stats["comandos_sem_alvo"] += 1
                    add("comando", rel, line, f"make {name}",
                        "não há Makefile na pasta para esse alvo")
                elif name in targets:
                    stats["comandos_ok"] += 1
                else:
                    stats["comandos_sem_alvo"] += 1
                    close = difflib.get_close_matches(name, sorted(targets), n=1, cutoff=0.5)
                    add("comando", rel, line, f"make {name}",
                        "o Makefile não tem esse alvo",
                        f"make {close[0]}" if close else "")
            elif tool == "python-m":
                if _module_exists(root, md.parent, name):
                    stats["comandos_ok"] += 1
                else:
                    stats["comandos_sem_alvo"] += 1
                    add("comando", rel, line, f"python -m {name}",
                        "nenhum módulo com esse nome na pasta (nem em src/)")
            else:
                scripts = _npm_scripts(md.parent)
                if scripts is None:
                    scripts = _npm_scripts(root)
                shown = f"{tool} run {name}" if tool in {"npm", "bun"} else f"{tool} {name}"
                if scripts is None:
                    stats["comandos_sem_alvo"] += 1
                    add("comando", rel, line, shown,
                        "não há package.json na pasta para esse script")
                elif name in scripts:
                    stats["comandos_ok"] += 1
                else:
                    stats["comandos_sem_alvo"] += 1
                    close = difflib.get_close_matches(name, sorted(scripts), n=1, cutoff=0.5)
                    add("comando", rel, line, shown,
                        "o package.json não tem esse script",
                        f"{tool} run {close[0]}" if close else "")

        def check_code(code, line, origin):
            for tool, name in commands_in(code):
                check_command(tool, name, line)
            for token in path_candidates(code):
                check_path(token, line, origin)

        for lineno, raw in enumerate(text.splitlines(), start=1):
            fence = re.match(r"^\s*(```|~~~)", raw)
            if fence:
                in_fence = not in_fence
                continue
            if in_fence:
                check_code(raw, lineno, "o bloco de código")
                continue

            spans = [m.group(2) for m in _CODESPAN_RE.finditer(raw)]
            for span in spans:
                check_code(span, lineno, "o trecho em código")
            prose = _CODESPAN_RE.sub(" ", raw)

            targets: list[str] = []
            refdef = _REFDEF_RE.match(prose)
            if refdef:
                targets.append(_link_target(refdef.group(1)))
            targets += [_link_target(m.group(2)) for m in _LINK_RE.finditer(prose)]
            targets += [m.group(1) for m in _AUTOLINK_RE.finditer(prose)]
            bare = _AUTOLINK_RE.sub(" ", _LINK_RE.sub(" ", prose))
            targets += [m.group(0).rstrip(".,;:!?")
                        for m in re.finditer(r"https?://[^\s<>)]+", bare)]

            for target in targets:
                if not target:
                    continue
                if _is_external(target):
                    result.external.append(ExternalLink(rel, lineno, target))
                    stats["externos_listados"] += 1
                    continue
                path_part, _, frag = target.partition("#")
                frag = unquote(frag)
                if not path_part:
                    if frag and frag in own_anchors:
                        stats["ancoras_ok"] += 1
                    elif frag:
                        stats["ancoras_quebradas"] += 1
                        close = difflib.get_close_matches(
                            frag, sorted(own_anchors), n=1, cutoff=0.5)
                        add("ancora", rel, lineno, target,
                            "nenhum título deste arquivo gera essa âncora",
                            f"#{close[0]}" if close else "")
                    continue
                decoded = unquote(path_part)
                dest = (md.parent / decoded)
                if not dest.exists() and (root / decoded).exists():
                    dest = root / decoded
                if not dest.exists():
                    stats["links_quebrados"] += 1
                    add("link", rel, lineno, target,
                        "o destino do link não existe no disco",
                        _suggest(decoded, known_files))
                elif frag and dest.is_file() and dest.suffix.lower() in {".md", ".markdown"}:
                    if frag in anchors_for(dest.resolve()):
                        stats["links_locais_ok"] += 1
                        stats["ancoras_ok"] += 1
                    else:
                        stats["ancoras_quebradas"] += 1
                        close = difflib.get_close_matches(
                            frag, sorted(anchors_for(dest.resolve())), n=1, cutoff=0.5)
                        add("ancora", rel, lineno, target,
                            "o arquivo existe, mas não tem título com essa âncora",
                            f"{path_part}#{close[0]}" if close else "")
                else:
                    stats["links_locais_ok"] += 1

    stats["arquivos_md"] = len(result.files)
    result.findings.sort(key=lambda f: (f.file, f.line, KIND_ORDER.index(f.kind), f.target))
    result.external.sort(key=lambda e: (e.file, e.line, e.url))
    stats["total_achados"] = len(result.findings)
    for kind in KIND_ORDER:
        stats[f"achados_{kind}"] = sum(1 for f in result.findings if f.kind == kind)
    result.stats = stats
    return result


def fold(text: str) -> str:
    """Remove acentos (utilidade para comparações tolerantes)."""
    return "".join(
        c for c in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(c)
    )
