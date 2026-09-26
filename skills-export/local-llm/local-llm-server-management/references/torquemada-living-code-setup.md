# torquemada: Living Code ("Дипси") local LLM setup

## Topology (verified 2026-08-27)
- llama.cpp binary: `/home/thomas/llama-b10470/llama-server`
- Model (canonical): `/home/thomas/LocalLLM/deepseek-coder-v2-16b-Q4_0.gguf` (8.9 GB, Q4_0)
- :8081 = llama-server (real), :8082 = n_ctx-rewrite proxy, :8080 = DANGER (stray default)
- Cron: `llama-server-living-code` START 23:00 (job `1be98f732053`), `llama-server-stop-living-code` STOP 07:00 (job `6c2e8046412d`)

## Start script (`~/.hermes/scripts/llama-server-start.sh`) — key points
- Greps `:8081` to detect "already running"; if absent, kills strays (`ss ... grep llama-server | pid=`), then launches:
  `-m $MODEL -c 65536 -ngl 16 --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 --no-mmap --parallel 2 --timeout 300 --port 8081 --host 0.0.0.0`
- After health OK, starts `llama-proxy.py` on :8082 if not already listening.

## Stop script (`~/.hermes/scripts/llama-server-stop-living-code.sh`)
- Kills all `llama-server` pids (ss grep), then `python3 .../llama-proxy` pids; SIGKILL fallback after 2s if :8081 still up.

## Proxy (`~/.hermes/scripts/llama-proxy.py`)
- b10470 bug: `/v1/models` reports `n_ctx=32768` even at `-c 65536`. Proxy rewrites `meta.n_ctx` → 65536.
- Clients reading context MUST use `http://127.0.0.1:8082/v1/models`.

## Stray-port diagnostic (the 2026-08-27 incident)
Symptom: server "not running" but a `llama-server` process exists.
Root cause: manual `./llama-server` with no `-p 8081` → landed on :8080 with `-c 512 -t 4`. Start script greps :8081, never saw it, so it looked down AND the zombie held RAM.
Fix: `for p in $(ss -tlnp|grep -oP 'pid=\K[0-9]+(?=.*llama-server)'); do kill $p; done` then relaunch.

## Real verification (never trust the log "started successfully" line alone)
```
curl -s --max-time 5 localhost:8081/health
curl -s --max-time 5 localhost:8082/v1/models | python3 -c "import sys,json;d=json.load(sys.stdin);print(d['data'][0]['id'],'n_ctx=',d['data'][0]['meta']['n_ctx'])"
curl -s --max-time 30 localhost:8081/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"local","messages":[{"role":"user","content":"ping"}],"max_tokens":16}'
```

## Move model into canonical storage (same-FS mv = instant)
```
mkdir -p ~/LocalLLM && mv ~/deepseek-coder-v2-16b-Q4_0.gguf ~/LocalLLM/
```
