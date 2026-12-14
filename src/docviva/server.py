"""Servidor local do DocViva — só 127.0.0.1, só biblioteca padrão."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .core import scan
from .report import grafico_svg
from .web import PAGE

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_DIR = PROJECT_ROOT / "exemplo"


class Handler(BaseHTTPRequestHandler):
    server_version = f"DocViva/{__version__}"

    # -- utilidades ------------------------------------------------------
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _error(self, status: int, message: str) -> None:
        self._json(status, {"error": message})

    def log_message(self, fmt, *args):  # silêncio: ferramenta local
        pass

    # -- rotas -----------------------------------------------------------
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/":
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/health":
            self._json(200, {"ok": True, "service": "ara405-docviva",
                             "version": __version__})
        elif path == "/api/demo":
            self._json(200, scan(EXAMPLE_DIR).to_dict())
        elif path == "/api/grafico.svg":
            svg = grafico_svg(scan(EXAMPLE_DIR))
            self._send(200, svg.encode("utf-8"), "image/svg+xml; charset=utf-8")
        elif path == "/api/scan":
            self._error(405, "use POST /api/scan com {\"path\": \"pasta\"}")
        else:
            self._error(404, f"rota não encontrada: {path}")

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path != "/api/scan":
            if path in {"/", "/api/health", "/api/demo", "/api/grafico.svg"}:
                self._error(405, "esta rota só aceita GET")
            else:
                self._error(404, f"rota não encontrada: {path}")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 65536:
            self._error(400, "corpo JSON ausente ou grande demais")
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._error(400, "corpo não é JSON válido")
            return
        folder = payload.get("path") if isinstance(payload, dict) else None
        if not isinstance(folder, str) or not folder.strip():
            self._error(400, "informe {\"path\": \"pasta\"} com a pasta a revisar")
            return
        target = Path(folder).expanduser()
        if not target.exists():
            self._error(404, f"pasta não encontrada: {folder}")
            return
        if not target.is_dir():
            self._error(400, f"não é uma pasta: {folder}")
            return
        self._json(200, scan(target).to_dict())

    def _method_not_allowed(self) -> None:
        self._error(405, f"método não permitido: {self.command}")

    do_PUT = _method_not_allowed
    do_DELETE = _method_not_allowed
    do_PATCH = _method_not_allowed


def make_server(port: int = 4050) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port: int = 4050) -> None:
    server = make_server(port)
    print(f"DocViva em http://127.0.0.1:{port} (Ctrl+C para encerrar)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDocViva encerrado.")
    finally:
        server.server_close()
