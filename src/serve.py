"""Minimal HTTP service: GET /ask?q=<question> (JSON), GET /healthz, and Prometheus metrics on another port.

Run: python src/serve.py --port 8080 --metrics-port 8000"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import threading
import time

import metrics
from ask import ask
from freshness import not_fresh


def _watch_freshness(every_s=300):
    """Keep rag_stale_runbooks current; runbooks go stale just by the calendar moving."""
    while True:
        metrics.STALE_RUNBOOKS.set(len(not_fresh()))
        time.sleep(every_s)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/healthz":
            return self._send(200, {"status": "ok"})
        if url.path == "/ask":
            q = (parse_qs(url.query).get("q") or [""])[0].strip()
            if not q or len(q) > 500:
                return self._send(400, {"error": "q is required and must be under 500 characters"})
            r = ask(q)
            # A fallback is a degraded success (200 with outcome=fallback), not a server error.
            return self._send(200, {k: r[k] for k in ("answer", "cited", "stale_sources", "outcome", "latency_s")})
        self._send(404, {"error": "not found"})

    def log_message(self, *args):  # keep the console quiet; metrics carry the signal
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--metrics-port", type=int, default=8000)
    a = ap.parse_args()
    metrics.serve(a.metrics_port)
    threading.Thread(target=_watch_freshness, daemon=True).start()
    print(f"serving on :{a.port}, metrics on :{a.metrics_port}/metrics")
    ThreadingHTTPServer(("0.0.0.0", a.port), Handler).serve_forever()
