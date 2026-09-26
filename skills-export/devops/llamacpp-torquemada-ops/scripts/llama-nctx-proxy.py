#!/usr/bin/env python3
"""
llama-nctx-proxy.py — fix for llama.cpp b10470 n_ctx discovery bug on torquemada.

PROBLEM: b10470 advertises n_ctx=32768 in GET /v1/models even when launched with
-c 65536. Hermes Agent CLI reads n_ctx from discovery and then refuses to start
("request (N tokens) exceeds the available context size (32768 tokens)").

FIX: this proxy listens on :8082, forwards everything to the real llama-server on
:8081, and rewrites n_ctx in the /v1/models response to the true value. Point
Hermes at http://localhost:8082 instead of :8081.

USAGE:
  python3 llama-nctx-proxy.py
  # then: hermes config set model.base_url http://localhost:8082
  #       hermes config set providers.llamacpp.base_url http://localhost:8082

Env overrides: LLAMA_PROXY_LISTEN (default 127.0.0.1:8082),
LLAMA_PROXY_UPSTREAM (default http://127.0.0.1:8081),
LLAMA_PROXY_N_CTX (default 65536).
"""
import http.server
import urllib.request
import json
import socketserver
import os

UPSTREAM = os.environ.get("LLAMA_PROXY_UPSTREAM", "http://127.0.0.1:8081")
LISTEN_HOST, LISTEN_PORT = os.environ.get("LLAMA_PROXY_LISTEN", "127.0.0.1:8082").split(":")
LISTEN_PORT = int(LISTEN_PORT)
REAL_N_CTX = int(os.environ.get("LLAMA_PROXY_N_CTX", "65536"))


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/v1/models"):
            try:
                with urllib.request.urlopen(f"{UPSTREAM}/v1/models", timeout=10) as resp:
                    data = json.loads(resp.read().decode())
                for m in data.get("data", []):
                    if "meta" in m:
                        m["meta"]["n_ctx"] = REAL_N_CTX
                body = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                self.send_error(502, str(e))
        else:
            self.proxy_pass("GET", None)

    def do_POST(self):
        self.proxy_pass("POST", self.rfile.read(int(self.headers.get("Content-Length", 0))))

    def proxy_pass(self, method, body):
        req = urllib.request.Request(f"{UPSTREAM}{self.path}", data=body, method=method)
        for k, v in self.headers.items():
            if k.lower() not in ("host", "content-length"):
                req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                data = resp.read()
                self.send_response(resp.status)
                for k, v in resp.headers.items():
                    if k.lower() not in ("transfer-encoding", "content-length", "connection"):
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except Exception as e:
            self.send_error(502, str(e))

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((LISTEN_HOST, LISTEN_PORT), Handler) as httpd:
        print(f"llama-nctx-proxy listening on :{LISTEN_PORT} -> {UPSTREAM} (n_ctx rewritten to {REAL_N_CTX})")
        httpd.serve_forever()
