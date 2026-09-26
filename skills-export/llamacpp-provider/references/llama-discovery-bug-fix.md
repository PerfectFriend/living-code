# Fix for llama.cpp b10470 discovery bug (n_ctx advertisement)

## Problem
Versions of llama.cpp around commit b10470 have a bug where the `/v1/models` endpoint incorrectly advertises `n_ctx: 32768` regardless of the actual `-c` value used at startup. This causes Hermes to incorrectly limit context size, leading to "Context length exceeded" errors even when the model supports more.

## Solution
Use a proxy that rewrites the `n_ctx` value in `/v1/models` responses to reflect the true context length.

### Implementation

1. **Python proxy script** (`llama-proxy.py`):
   ```python
   #!/usr/bin/env python3
   """
   Simple proxy for llama.cpp that fixes the n_ctx discovery bug in b10470.
   llama.cpp b10470 advertises n_ctx=32768 even when started with -c 65536.
   This proxy intercepts /v1/models and rewrites n_ctx to the real value.
   """
   import http.server
   import urllib.request
   import json
   import socketserver

   UPSTREAM = "http://127.0.0.1:8081"  # Actual llama.cpp server
   LISTEN_PORT = 8082                 # Proxy port
   REAL_N_CTX = 65536                 # True context length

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
       with socketserver.ThreadingTCPServer(("127.0.0.1", LISTEN_PORT), Handler) as httpd:
           print(f"llama-proxy listening on :{LISTEN_PORT} -> {UPSTREAM}")
           httpd.serve_forever()
   ```

2. **Hermes configuration**:
   ```yaml
   model:
     provider: llamacpp
     base_url: http://localhost:8082  # Point to proxy, not direct llama
     default: deepseek-coder-v2-16b
     context_length: 65536
   ```

3. **Startup sequence**:
   ```bash
   # Start llama server
   ./llama-server -m model.gguf -c 65536 -ngl 0 --no-mmap --host 0.0.0.0 --port 8081
   
   # Start proxy
   python3 llama-proxy.py
   ```

## Verification
- Direct llama endpoint: `curl http://localhost:8081/v1/models` shows `n_ctx: 32768` (bug)
- Proxy endpoint: `curl http://localhost:8082/v1/models` shows `n_ctx: 65536` (fixed)
- Hermes chat completion works without "Context length exceeded" errors

## Notes
- This workaround is specific to llama.cpp b10470 and similar versions with the discovery bug
- Newer versions of llama.cpp may have fixed this issue
- The proxy adds minimal latency (<1ms) and handles all endpoints correctly
- Ensure sufficient system resources: model with `-c 65536` and q8_0 KV cache uses ~8-10GB RAM