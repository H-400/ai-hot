#!/usr/bin/env python3
"""AI-Hot 本地服务：提供热点 JSON API 与手机端静态页面。"""
import json
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

BASE = Path(__file__).resolve().parent.parent
APP = BASE
DATA = BASE / "data"
FETCH = BASE / "server" / "fetch.py"
PORT = 8090


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/news":
            qs = parse_qs(parsed.query)
            category = qs.get("category", [None])[0]
            news = json.loads((DATA / "news.json").read_text(encoding="utf-8"))
            items = news["items"]
            if category in ("model", "agent"):
                items = [i for i in items if i["category"] == category]
            self._send_json({**news, "items": items, "count": len(items)})
            return

        if parsed.path == "/api/refresh":
            result = subprocess.run(
                [sys.executable, str(FETCH)], capture_output=True, text=True, timeout=120
            )
            self._send_json({
                "ok": result.returncode == 0,
                "log": (result.stdout + result.stderr).strip(),
            })
            return

        if parsed.path in ("/", "/index.html"):
            body = (APP / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        self._send_json({"error": "not found"}, 404)

    def log_message(self, fmt, *args):
        print("[server]", fmt % args)


if __name__ == "__main__":
    subprocess.run([sys.executable, str(FETCH)], capture_output=True, text=True)
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"AI-Hot running on http://0.0.0.0:{PORT}")
    server.serve_forever()
