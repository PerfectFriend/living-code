---
name: local-model-audit
description: Use when auditing on-disk AI models and local run options.
version: 1.0.0
author: Hermes Agent
---

# Local model inventory & local inference audit

## When to Use
- Asked what AI model files exist on disk, how much space they take, or whether they can run locally (llama.cpp / ollama).

## Procedure

1. Scan each mount separately — `find / -xdev` skips other filesystems (USB /mnt/...):
   `find / -xdev -type f \( -iname '*.gguf' -o -iname '*.safetensors' -o -iname '*.onnx' -o -iname '*.ggml' -o -iname '*.pth' -o -iname '*.ckpt' -o -iname '*.pt' -o -iname '*.bin' \) -size +50M 2>/dev/null`
   then repeat per extra mount from `df -h`.
2. HF cache blobs are extensionless, so extension finds miss them — size per repo instead:
   `du -sh ~/.cache/huggingface/hub/models--* | sort -rh`
   per-blob: `find ~/.cache/huggingface/hub/models--* -path '*blobs*' -type f -size +20M -exec ls -la {} \;`
   Partial downloads carry `*.downloadInProgress` / `*.incomplete` markers — list them as partial, not usable.
3. Ollama: blobs are sha256-named in ~/.ollama/models/blobs; map to model names via ~/.ollama/models/manifests. `ollama list` needs the server running — read manifests directly for an offline audit.
4. snap apps keep their own HF cache: /var/snap/<app>/common/.cache/huggingface.
5. Say explicitly which dirs were unreadable without sudo (/var/lib/<svc>, /root) — do not claim a complete scan.
6. Report grouped by class (LLM GGUF / diffusion / STT / TTS / embeddings) with path + size per file and a total.

## Local inference feasibility

- llama.cpp on this host: `~/build/bin/llama-server`, `~/build/bin/llama-cli` (symlinks into the build-vk bin), built Vulkan-only (CMakeCache: GGML_VULKAN=ON, GGML_HIP/CUDA/METAL=OFF; no ROCm installed, torch is CPU-only). Runs on the HawkPoint1 iGPU via Vulkan.
- The GPU is UMA: read VRAM live from `/sys/devices/pci0000:00/0000:00:08.1/0000:c4:00.0/mem_info_vram_total` (8 GiB at last check) — it is carved from system RAM, so VRAM and free RAM are ONE budget; the desktop permanently occupies part of it.
- Fit rule: weights + KV cache must fit in free VRAM or the box thrashes into swap (swap is only 512 MiB and is often 100% full). 9B Q4 (~5.5 GB weights) does not fit alongside a desktop session; <=1B Q4 does.
- whisper ggml-*.bin need whisper.cpp binaries, diffusion GGUF/safetensors need an image pipeline — llama-server runs text LLMs only.
- Check standing bans before starting anything local: communication-preferences forbids local llama.cpp on this host (VRAM/swap hangs); Hermes uses remote providers only. Never launch it unless the user explicitly overrides, and then only a small GGUF with a small context.

## Host model map

references/host-model-map.md — the dirs and files found on this host. Verify sizes live before quoting them.
