# -*- coding: utf-8 -*-
"""
server.py — خادم خفيف جداً للمكتب المرئي (مكتبة بايثون القياسية فقط).
التشغيل:  python office/server.py  ثم افتح  http://localhost:8787
"""
from __future__ import annotations

import json
import mimetypes
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from core import Office  # noqa: E402

OFFICE = Office(BASE)
PORT = int(os.getenv("OFFICE_PORT", "8787"))
HOST = os.getenv("OFFICE_HOST", "0.0.0.0")


class Handler(BaseHTTPRequestHandler):
    server_version = "NewFutureOffice/1.0"

    # ----------------------------------------------------------- helpers
    def _json(self, payload, code=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    def _static(self, rel: str, ctype: str | None = None):
        p = (BASE / rel.lstrip("/")).resolve()
        if not str(p).startswith(str(BASE)) or not p.exists() or not p.is_file():
            self.send_error(404, "not found")
            return
        data = p.read_bytes()
        ctype = ctype or mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):  # quieter console
        if os.getenv("OFFICE_VERBOSE"):
            super().log_message(fmt, *args)

    # ------------------------------------------------------------- GET
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html", "/office.html"):
            return self._static("office.html", "text/html; charset=utf-8")
        if path == "/office.css":
            return self._static("office.css")
        if path == "/office.js":
            return self._static("office.js")
        if path == "/api/state":
            return self._json(OFFICE.state())
        if path == "/api/events":
            return self._sse()
        if path.startswith("/files/"):
            return self._download(unquote(path[len("/files/"):]))
        self.send_error(404, "not found")

    # ------------------------------------------------------------ POST
    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/shift":
            started = OFFICE.start_shift()
            return self._json({"ok": started, "msg": "بدأت الوردية" if started else "there is a shift running"})
        if path == "/api/task/review":
            data = self._read_json()
            try:
                OFFICE.approve(int(data.get("id")), bool(data.get("approve", True)))
            except Exception as e:  # noqa: BLE001
                return self._json({"ok": False, "error": str(e)}, 400)
            return self._json({"ok": True})
        if path == "/api/reset":
            OFFICE.reset()
            return self._json({"ok": True})
        if path == "/api/config":
            data = self._read_json()
            from core import CONFIG_PATH
            cfg = OFFICE.config()
            cfg.update({k: v for k, v in data.items() if k in ("project", "supervisor")})
            CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            return self._json({"ok": True, "config": cfg})
        self.send_error(404, "not found")

    # ------------------------------------------------------------- SSE
    def _sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        q = OFFICE.subscribe()
        try:
            self.wfile.write(b": connected\n\n")
            self.wfile.flush()
            while True:
                try:
                    row = q.get(timeout=15)
                except Exception:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    continue
                data = json.dumps(row, ensure_ascii=False)
                self.wfile.write(f"data: {data}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            OFFICE.unsubscribe(q)

    # -------------------------------------------------------- download
    def _download(self, rel: str):
        p = (OFFICE.outputs / rel).resolve()
        if not str(p).startswith(str(OFFICE.outputs.resolve())) or not p.exists() or not p.is_file():
            self.send_error(404, "not found")
            return
        data = p.read_bytes()
        # أسماء الملفات العربية: نرسلها بترميز RFC 5987 لأن الترويسات latin-1
        quoted = quote(p.name, safe="")
        ascii_name = p.name.encode("ascii", "ignore").decode("ascii") or "file"
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(str(p))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition",
                         f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{quoted}')
        self.end_headers()
        self.wfile.write(data)


def main():
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"\n  🏢  المكتب المرئي — نيو فيوتشر")
    print(f"  ➜  افتح:  http://localhost:{PORT}")
    print(f"  ➜  المحرك: {'متصل (' + OFFICE.llm.label + ')' if OFFICE.llm.online else 'محلي بدون إنترنت'}")
    print(f"  ➜  Ctrl+C للإيقاف\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  تم الإيقاف.")
        srv.shutdown()


if __name__ == "__main__":
    main()
