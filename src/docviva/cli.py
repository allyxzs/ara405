"""CLI do ARA 405 DocViva: demo, scan, serve, grafico, help."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import __version__
from .core import scan
from .report import format_report, grafico_svg
from .server import EXAMPLE_DIR, PROJECT_ROOT, serve

HELP = """ARA 405 DocViva — a documentação, conferida com o disco.

Uso:
  bin/ara405 demo              Revisa o exemplo embutido (com drift real)
  bin/ara405 scan <pasta>      Revisa a pasta; sai 1 se houver drift
  bin/ara405 scan <pasta> --json
                               O mesmo, em JSON
  bin/ara405 serve [--port N]  Interface web em 127.0.0.1:4050
  bin/ara405 grafico [saida]   Gera o gráfico SVG (padrão: assets/grafico.svg)
  bin/ara405 help              Esta ajuda

O que é conferido, sem rede:
  - links locais e imagens citados em README/*.md que não existem
  - âncoras internas (#titulo) sem título correspondente
  - caminhos em `código` e blocos de código que não existem
  - `make X`, `npm run X`, `yarn X`, `pnpm run X`, `python -m x`
    sem alvo correspondente no Makefile/package.json/módulo
Links externos são apenas listados, nunca buscados.
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in {"help", "-h", "--help"}:
        print(HELP)
        return 0
    cmd, rest = args[0], args[1:]

    if cmd == "demo":
        result = scan(EXAMPLE_DIR)
        print(format_report(result, "DocViva — demo (exemplo embutido, com drift real)"),
              end="")
        return 0

    if cmd == "scan":
        as_json = "--json" in rest
        positional = [a for a in rest if not a.startswith("--")]
        if len(positional) != 1:
            print("uso: bin/ara405 scan <pasta> [--json]", file=sys.stderr)
            return 2
        folder = Path(positional[0]).expanduser()
        if not folder.is_dir():
            print(f"pasta não encontrada: {positional[0]}", file=sys.stderr)
            return 2
        result = scan(folder)
        if as_json:
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(format_report(result, "DocViva — revisão da pasta"), end="")
        return 1 if result.findings else 0

    if cmd == "serve":
        port = 4050
        if "--port" in rest:
            idx = rest.index("--port")
            try:
                port = int(rest[idx + 1])
            except (IndexError, ValueError):
                print("uso: bin/ara405 serve [--port N]", file=sys.stderr)
                return 2
        serve(port)
        return 0

    if cmd == "grafico":
        out = Path(rest[0]) if rest else PROJECT_ROOT / "assets" / "grafico.svg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(grafico_svg(scan(EXAMPLE_DIR)), encoding="utf-8")
        print(f"gráfico escrito em {out}")
        return 0

    if cmd in {"--version", "version"}:
        print(f"ara405-docviva {__version__}")
        return 0

    print(f"comando desconhecido: {cmd}\n\n{HELP}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
