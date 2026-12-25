"""The page: one self-contained file, and a local server that adds bounded scenarios to it.

The server answers three requests and nothing else: the page, its icon (none) and one scenario. It listens on this computer only,
reads no path or code from a request, takes one scenario at a time, and keeps nothing.
"""

from __future__ import annotations

import base64
import hashlib
import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from bdpl.ui import evidence, scenario

HOST = "127.0.0.1"
MAX_BODY = 8192
PAGE = Path(__file__).parent / "page"
API = "/api/escenario"


def _inline(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def page(live: bool, root: Path = Path()) -> tuple[bytes, str]:
    """(HTML, content security policy). ``live`` turns on the scenario form; without it the page is read-only."""
    parts = {n: (PAGE / n).read_text(encoding="utf-8") for n in ("index.html", "style.css", "app.js", "relato.js")}
    parts["app.js"] = parts["app.js"].replace("/*RELATO*/", parts["relato.js"])
    choices = {"own_cap": scenario.OWN_CAP, "limits": {k: list(v) for k, v in scenario._LIMITS.items()}, "max_events": scenario.MAX_EVENTS, "max_rules": scenario.MAX_RULES, "rules": list(scenario.RULES)}
    html = parts["index.html"].replace("/*STYLE*/", parts["style.css"]).replace("/*APP*/", parts["app.js"])
    html = html.replace("/*DATA*/", _inline(evidence.bundle(root))).replace("/*CONFIG*/", _inline({"live": live, "api": API, **choices}))
    digest = lambda text: "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"
    policy = (f"default-src 'none'; script-src {digest(parts['app.js'])}; style-src {digest(parts['style.css'])}; img-src data:; connect-src 'self'; "
              "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    return html.encode(), policy


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, desk: scenario.Desk):
        super().__init__((HOST, port), Handler)
        self.desk, self.busy = desk, threading.Lock()
        self.html, self.policy = page(live=True)
        here = self.server_address[1]
        self.names = {f"{HOST}:{here}", f"localhost:{here}"}


class Handler(BaseHTTPRequestHandler):
    server: Server
    timeout = 30
    server_version, sys_version = "BDPL", ""

    def _send(self, status: HTTPStatus, body: bytes, kind: str) -> None:
        self.send_response(status)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body)), "Content-Security-Policy": self.server.policy, "X-Content-Type-Options": "nosniff",
                     "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: HTTPStatus, data: Any) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _refuse(self, status: HTTPStatus, message: str) -> None:
        self.close_connection = True
        self._json(status, {"problems": [{"field": "", "message": message}]})

    def _ours(self) -> bool:
        """Another site open in the same browser may not use this server, under its own name or a borrowed one."""
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in self.server.names and (origin is None or origin.removeprefix("http://") in self.server.names)

    def do_GET(self) -> None:
        if not self._ours():
            self._refuse(HTTPStatus.FORBIDDEN, "origen no permitido")
        elif self.path == "/":
            self._send(HTTPStatus.OK, self.server.html, "text/html; charset=utf-8")
        else:
            self._refuse(HTTPStatus.NOT_FOUND, "no existe")

    def do_POST(self) -> None:
        if not self._ours():
            return self._refuse(HTTPStatus.FORBIDDEN, "origen no permitido")
        if self.path != API:
            return self._refuse(HTTPStatus.NOT_FOUND, "no existe")
        if self.headers.get_content_type() != "application/json":
            return self._refuse(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "se espera JSON")
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or int(size) > MAX_BODY:
            return self._refuse(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "el pedido es demasiado grande")
        try:
            asked = scenario.read(self.rfile.read(int(size)))
        except scenario.ScenarioError as exc:
            return self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"problems": exc.problems})
        if not self.server.busy.acquire(blocking=False):
            return self._refuse(HTTPStatus.TOO_MANY_REQUESTS, "ya hay un escenario en marcha; espera unos segundos")
        try:
            got = scenario.run(self.server.desk, asked)
        except scenario.ScenarioError as exc:
            return self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"problems": exc.problems})
        finally:
            self.server.busy.release()
        self._json(HTTPStatus.OK, got)

    def log_message(self, format: str, *args: Any) -> None:
        pass


__all__ = ["API", "HOST", "MAX_BODY", "Server", "page"]
