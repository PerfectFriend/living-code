---
name: llamacpp-torquemada-ops
description: Use when operating llama.cpp on torquemada (ops lessons).
---

# llama.cpp on torquemada — day-to-day operations

Working config + benchmarks live in `mlops/inference/llama-cpp` skill
(`references/amd-rdna3-igpu-vulkan.md`). This skill covers operational lessons.

## Startup timing: health check needs ~1-2 minutes
With `-c 65536` (recommended), loading 8.9GB Q4_0 takes **~60s** incl. Vulkan layer upload.
A 30×2s=60s health loop may hit ERROR during warmup — poll up to 2 min.

## Port map on torquemada (check before launch)
```bash
ss -ltnp | grep -E ':(8081|8080|8000|3000|3001|18081) '
```
- :3000/:3001 SuperGuard dashboard · :8000 PXNode API · :18000 node · **:8081 llama-server only**

## systemd disabled BY DESIGN
`systemctl disable llama-server` was intentional. Cron-only operation via Hermes:
`llama-server-living-code` (start 23:00), `llama-server-stop-living-code` (stop 07:00).
Do NOT re-enable autostart; server down during the day is correct behavior.

## Memory cleanup after stopping llama
Killing llama leaves ~3–4 GB of model pages in swap:
```bash
sudo swapoff /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
sync && echo 3 | sudo tee /proc/sys/vm/drop_caches
```
`swapon -a` right after `swapoff -a` fails "Device or resource busy" — mkswap between.

## GGUF rescue from deleted Ollama blobs
Ollama blobs are raw GGUFs without extension; copy before deleting Ollama:
```bash
cp /usr/share/ollama/.ollama/models/blobs/sha256-<hash> ~/model.gguf
xxd ~/model.gguf | head   # verify magic bytes GGUF
```

## Critical pitfall: --mlock + 160k context = permanent hang (2026-08-22)

When llama-server appears to "not respond" while the port is open and `ss` shows it listening, check:
- The **startup script** (`~/.hermes/scripts/llama-server-start.sh`) must use **`-c 65536`**, NOT `-c 160000`.
  `-c 160000` with q8_0 KV cache reserves ~8GB VRAM/RAM.
- `--mlock` must be **omitted** from the launch flags. With mlock, the process
  gets `SIGSTOP`-like behaviour under memory pressure — requests queue in the
  server's accept slot and never complete, so `/` and `/health` hang while
  `ss` still shows `LISTEN`.
- Symptom in logs: `prompt processing, n_tokens = 2048, progress = 0.04, t = 24.24 s`
  followed by `cancel task` — Hermes timeouts fire before the oversized prompt finishes eval.

**Fix sequence:** kill the mlock'd server, edit the script (`-c 65536`, drop `--mlock`), restart.

## Model registry (verified on host)
- `/home/thomas/deepseek-coder-v2-16b-Q4_0.gguf` — 8.9GB, ~19 tok/s @160k ✅ production
- Qwen3.8-27B IQ1_M (`-hf unsloth/Qwen3.8-27B-GGUF:UD-IQ1_M`) — 4 tok/s ❌ removed

## Hermes provider gotchas (2026-08-22)
- Agent error `No LLM provider configured` = missing `model.provider` key in
  `~/.hermes/config.yaml`. Fix: `hermes config set model.provider nvidia`.
- YAML keys containing dots (model id `nemotron-3.5-lightning`) get split by
  `hermes config set` into nested maps (`nemotron-3:` → `5-lightning:`...).
  Verify config.yaml with read_file after setting dotted ids; fix nested mess by direct edit.
