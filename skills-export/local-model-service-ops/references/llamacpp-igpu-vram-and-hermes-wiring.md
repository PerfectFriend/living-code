# llama.cpp on an iGPU: VRAM budget, context size, Hermes wiring

Concrete recipe for hosting one or two GGUF models on a Radeon 780M (8 GB shared VRAM, 16 GB host
RAM) and exposing them to Hermes Agent.

## 1. Measure before starting

```bash
cat /sys/class/drm/card*/device/mem_info_vram_total   # card capacity
cat /sys/class/drm/card*/device/mem_info_vram_used     # current use
free -m | head -2                                       # host RAM + available
```

`mem_info_vram_used` on an 780M includes the model's KV cache, not only the weights.

## 2. Start the server

```bash
llama-server --device Vulkan0 -m /path/model-Q4_K_M.gguf \
  --host 127.0.0.1 --port 8082 --ctx-size 65536 \
  --cache-type-k q8_0 --cache-type-v q8_0 --n-gpu-layers 99 \
  --jinja --alias <model-id>
```

- `--ctx-size 65536` is the floor for Hermes (section 4).
- `--alias` fixes the model id the endpoint reports; keep it identical to the id used in the Hermes
  alias and in the protocol's allowlist.
- `--n-gpu-layers` is the partial-offload lever: when the card cannot hold weights + KV, lower it
  and let the remaining layers run on the host CPU.
- After start, re-read `mem_info_vram_used` and `free -m`: both budgets must keep headroom.

Systemd unit (survives the agent shell):

```ini
[Unit]
Description=llama-server local model

[Service]
ExecStart=/path/llama-server --device Vulkan0 -m /path/model.gguf --port 8082 --host 127.0.0.1 --ctx-size 65536 --n-gpu-layers 99
Restart=always

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload && systemctl --user restart <unit>
curl -s -m 4 http://127.0.0.1:8082/health   # {"status":"ok"}
```

## 3. Verify the model directly (before touching the agent framework)

```bash
curl -s -m 120 http://127.0.0.1:8082/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"<alias>","messages":[{"role":"user","content":"ping"}],"max_tokens":32}' \
  | python3 -c "import sys,json;d=json.load(sys.stdin);print(d['choices'][0]['message']['content'])"
curl -s -m 5 http://127.0.0.1:8082/props \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['default_generation_settings']['n_ctx'])"
```

`/props` is where the served context is visible — use it when the framework complains about a window
size. `/health` distinguishes "listening" from "model loaded".

## 4. Hermes wiring

```bash
hermes config set model.aliases.<alias>.model <model-id>
hermes config set model.aliases.<alias>.provider custom
hermes config set model.aliases.<alias>.base_url http://127.0.0.1:8082/v1
```

- `~/.hermes/config.yaml` must not be edited by file-writing tools (guard); `hermes config set` is the
  supported path.
- `hermes config set` converts `api_key` values into `${HERMES_PROVIDER_<NAME>_<HASH>_API_KEY}`
  references; the variable must exist in the profile `.env` or the provider is unauthenticated. A
  local endpoint needs no real key, but the reference must resolve.

Then exercise the route and read the failure from the log, not from the CLI banner:

```bash
hermes -p default -z 'Ответь одним словом: ГОТОВ' --model <alias> --provider custom
tail -40 ~/.hermes/logs/errors.log | grep -A5 -iE 'ValueError|context window'
```

Typical causes, in order:
1. context window below Hermes' 64K minimum -> restart the server with `-c 65536`;
2. the alias `base_url` points at the wrong port -> confirm with `/health`;
3. host memory pressure (two models + agent gateway) -> check `free -m` and the memory-pressure
   warnings in `~/.hermes/logs/agent.log`.

## 5. Two models on one card

Trim the first model's context (a 256k window alone filled 8 GB of VRAM), then start the second with a
smaller `--n-gpu-layers`. Check both budgets after each start, and keep the KV cache type explicit
(q8 halves RAM against f16 at the same context). Benchmark both on the same prompt before promoting a
model into a protocol route: a bigger checkpoint is not automatically a better worker.
