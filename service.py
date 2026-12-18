"""Read-only HTTP interface to the planner for a local lab."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os

from planner import HERE, plan

SAMPLE = json.loads((HERE / "sample.json").read_text())


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, status=200, kind="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/":
            self.reply((HERE / "demo.html").read_bytes(), kind="text/html")
        elif self.path == "/health":
            self.reply({"status": "ok", "node": self.server.node})
        elif self.path == "/sample":
            self.reply(SAMPLE)
        elif self.path == "/metrics":
            self.reply(f"order_plan_requests_total {self.server.requests}\n".encode(),
                       kind="text/plain")
        else:
            self.reply({"error": "Not found"}, 404)

    def do_POST(self):
        if self.path != "/plan":
            return self.reply({"error": "Not found"}, 404)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 100000:
                return self.reply({"error": "Invalid body size"}, 413)
            data = json.loads(self.rfile.read(size))
            result = plan(data)
        except (ValueError, RecursionError):
            return self.reply({"error": "Invalid batch"}, 400)
        with self.server.lock:
            self.server.requests += 1
        self.reply(result)


def create(host="127.0.0.1", port=0, node="local"):
    import threading
    server = ThreadingHTTPServer((host, port), Handler)
    server.node, server.requests, server.lock = node, 0, threading.Lock()
    return server


if __name__ == "__main__":
    with create(os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8080")),
                os.getenv("NODE", "local")) as server:
        server.serve_forever()
