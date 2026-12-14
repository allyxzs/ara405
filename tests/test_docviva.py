"""Testes do ARA 405 DocViva (unittest, só biblioteca padrão)."""

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from docviva import __version__  # noqa: E402
from docviva.cli import main  # noqa: E402
from docviva.core import (  # noqa: E402
    anchors_of, commands_in, headings_of, path_candidates, scan, slugify,
)
from docviva.report import format_report, grafico_svg  # noqa: E402
from docviva.server import EXAMPLE_DIR, make_server  # noqa: E402


def write(base: Path, rel: str, content: str) -> Path:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class SlugTest(unittest.TestCase):
    def test_basico(self):
        self.assertEqual(slugify("Uso rápido"), "uso-rápido")
        self.assertEqual(slugify("Configuração & Ajustes!"), "configuração--ajustes")
        self.assertEqual(slugify("`make test` agora"), "make-test-agora")
        self.assertEqual(slugify("[Guia](docs/guia.md)"), "guia")
        self.assertEqual(slugify("Versão 2.0"), "versão-20")

    def test_titulos_e_repetidos(self):
        text = "# Título\n\n## Uso\n\n## Uso\n\n```\n## Não é título\n```\n"
        anchors = [a for _, _, a in headings_of(text)]
        self.assertEqual(anchors, ["título", "uso", "uso-1"])
        self.assertIn("uso-1", anchors_of(text))

    def test_setext_e_explicita(self):
        text = "Guia rápido\n===========\n\n## Instalação {#instalar}\n"
        self.assertEqual(anchors_of(text), {"guia-rápido", "instalar"})


class ExtractionTest(unittest.TestCase):
    def test_caminhos(self):
        got = path_candidates("rode src/app.py e config/modelo.toml, veja README.md")
        self.assertEqual(got, ["src/app.py", "config/modelo.toml", "README.md"])
        self.assertEqual(path_candidates("./scripts/subir.sh ../docs/guia.md"),
                         ["./scripts/subir.sh", "../docs/guia.md"])
        self.assertEqual(path_candidates("https://example.org/a/b.py"), [])
        self.assertEqual(path_candidates("github.com/allyxzs/ara405"), [])
        self.assertEqual(path_candidates("/etc/hosts $HOME/x.py <pasta>/y.py"), [])
        self.assertEqual(path_candidates("versão 3.12 e nota 1.5"), [])

    def test_comandos(self):
        self.assertIn(("make", "test"), commands_in("make test"))
        self.assertIn(("make", "build"), commands_in("make -j4 build"))
        self.assertIn(("npm", "dev"), commands_in("npm run dev"))
        self.assertIn(("npm", "test"), commands_in("npm test"))
        self.assertNotIn(("npm", "install"), commands_in("npm install"))
        self.assertIn(("yarn", "lint"), commands_in("yarn lint"))
        self.assertIn(("pnpm", "build"), commands_in("pnpm run build"))
        self.assertIn(("python-m", "app.main"), commands_in("python -m app.main"))
        self.assertEqual(commands_in("echo make-believe"), [])


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pasta_limpa(self):
        write(self.base, "README.md",
              "# Projeto\n\nVeja o [guia](docs/guia.md#uso) e rode `make test`.\n"
              "O código é `src/app.py`. Site: https://example.org\n")
        write(self.base, "docs/guia.md", "# Guia\n\n## Uso\n\n[voltar](../README.md)\n")
        write(self.base, "src/app.py", "print('oi')\n")
        write(self.base, "Makefile", "test:\n\tpython3 -m unittest\n")
        result = scan(self.base)
        self.assertEqual(result.findings, [])
        self.assertEqual(result.stats["arquivos_md"], 2)
        self.assertEqual(result.stats["externos_listados"], 1)
        self.assertEqual(result.stats["comandos_ok"], 1)
        self.assertEqual(result.stats["links_locais_ok"], 2)
        self.assertEqual(main(["scan", str(self.base)]), 0)

    def test_drift_completo(self):
        write(self.base, "README.md",
              "# Projeto\n\n[sumiu](docs/sumiu.md) [âncora](#nada)\n"
              "`config/exemplo.toml` e `make publicar` e `npm run build`\n")
        write(self.base, "config/modelo.toml", "[x]\n")
        write(self.base, "Makefile", "test:\n\techo ok\n")
        write(self.base, "package.json", json.dumps({"scripts": {"dev": "x"}}))
        result = scan(self.base)
        kinds = [f.kind for f in result.findings]
        self.assertEqual(kinds.count("link"), 1)
        self.assertEqual(kinds.count("ancora"), 1)
        self.assertEqual(kinds.count("caminho"), 1)
        self.assertEqual(kinds.count("comando"), 2)
        caminho = [f for f in result.findings if f.kind == "caminho"][0]
        self.assertEqual(caminho.suggestion, "config/modelo.toml")
        self.assertEqual(main(["scan", str(self.base)]), 1)

    def test_sem_makefile_nem_package(self):
        write(self.base, "README.md", "# P\n\n`make test` e `npm run dev`\n")
        result = scan(self.base)
        self.assertEqual(result.stats["comandos_sem_alvo"], 2)
        details = " ".join(f.detail for f in result.findings)
        self.assertIn("Makefile", details)
        self.assertIn("package.json", details)

    def test_codigo_nao_vira_link(self):
        write(self.base, "README.md",
              "# P\n\n`[não é link](sumiu.md)`\n\n```md\n[outro](sumiu2.md)\n```\n")
        result = scan(self.base)
        self.assertEqual([f for f in result.findings if f.kind == "link"], [])

    def test_ignora_pastas_de_dependencia(self):
        write(self.base, "README.md", "# P\n")
        write(self.base, "node_modules/pacote/README.md", "[x](sumiu.md)\n")
        write(self.base, ".git/README.md", "[x](sumiu.md)\n")
        result = scan(self.base)
        self.assertEqual(result.files, ["README.md"])
        self.assertEqual(result.findings, [])

    def test_referencia_e_imagem(self):
        write(self.base, "README.md",
              "# P\n\n![logo](assets/logo.png)\n\n[guia][g]\n\n[g]: docs/guia.md\n")
        result = scan(self.base)
        self.assertEqual(result.stats["links_quebrados"], 2)

    def test_python_m(self):
        write(self.base, "README.md", "# P\n\n`python -m app` e `python -m sumiu`\n")
        write(self.base, "src/app.py", "print(1)\n")
        result = scan(self.base)
        self.assertEqual(result.stats["comandos_ok"], 1)
        self.assertEqual(result.stats["comandos_sem_alvo"], 1)
        self.assertEqual(result.findings[0].target, "python -m sumiu")

    def test_deterministico(self):
        a, b = scan(EXAMPLE_DIR), scan(EXAMPLE_DIR)
        self.assertEqual(a.to_dict(), b.to_dict())
        self.assertEqual(format_report(a, "t"), format_report(b, "t"))


class DemoTest(unittest.TestCase):
    def test_valores_reais_do_exemplo(self):
        result = scan(EXAMPLE_DIR)
        s = result.stats
        self.assertEqual(s["arquivos_md"], 2)
        self.assertEqual(s["titulos"], 4)
        self.assertEqual(s["total_achados"], 9)
        self.assertEqual(s["achados_link"], 2)
        self.assertEqual(s["achados_ancora"], 2)
        self.assertEqual(s["achados_caminho"], 3)
        self.assertEqual(s["achados_comando"], 2)
        self.assertEqual(s["links_locais_ok"], 2)
        self.assertEqual(s["ancoras_ok"], 2)
        self.assertEqual(s["caminhos_ok"], 2)
        self.assertEqual(s["comandos_ok"], 4)
        self.assertEqual(s["externos_listados"], 2)
        targets = {f.target for f in result.findings}
        self.assertIn("docs/instalacao.md", targets)
        self.assertIn("make publicar", targets)
        self.assertIn("npm run build", targets)
        self.assertIn("#configuracao-avancada", targets)

    def test_grafico_confere_com_o_arquivo(self):
        svg = grafico_svg(scan(EXAMPLE_DIR))
        self.assertIn("9 achado(s)", svg)
        self.assertEqual(svg, grafico_svg(scan(EXAMPLE_DIR)))
        committed = (ROOT / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(svg, committed)

    def test_cli(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["help"]), 0)
        self.assertEqual(main(["scan"]), 2)
        self.assertEqual(main(["scan", "/pasta/que/nao/existe-405"]), 2)
        self.assertEqual(main(["comando-inventado"]), 2)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "grafico.svg"
            self.assertEqual(main(["grafico", str(out)]), 0)
            self.assertTrue(out.read_text(encoding="utf-8").startswith("<svg"))


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, path, method="GET", payload=None, raw=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = raw if raw is not None else (
            json.dumps(payload).encode() if payload is not None else None)
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_pagina_e_saude(self):
        status, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("Doc", body)
        self.assertIn("A documentação, conferida com o disco.", body)
        status, body = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["version"], __version__)

    def test_demo_e_grafico(self):
        status, body = self.request("/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["stats"]["total_achados"], 9)
        status, body = self.request("/api/grafico.svg")
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith("<svg"))

    def test_scan_post(self):
        status, body = self.request("/api/scan", "POST", {"path": str(EXAMPLE_DIR)})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["stats"]["arquivos_md"], 2)

    def test_erros_400_404_405(self):
        self.assertEqual(self.request("/api/scan", "POST", {})[0], 400)
        self.assertEqual(self.request("/api/scan", "POST", {"path": 42})[0], 400)
        self.assertEqual(self.request("/api/scan", "POST", raw=b"nao-json")[0], 400)
        self.assertEqual(
            self.request("/api/scan", "POST", {"path": "/nao/existe-405"})[0], 404)
        self.assertEqual(self.request("/rota-inventada")[0], 404)
        self.assertEqual(self.request("/api/scan")[0], 405)
        self.assertEqual(self.request("/api/demo", "POST", {})[0], 405)
        self.assertEqual(self.request("/", "DELETE")[0], 405)
        status, body = self.request("/api/scan", "POST",
                                     {"path": str(ROOT / "README.md")})
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(body))


if __name__ == "__main__":
    unittest.main()
