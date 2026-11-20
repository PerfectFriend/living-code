# llama.cpp + Vulkan serving on the AMD 780M iGPU (verified recipe)

Use when ROCm/HIP is broken or absent and a local GGUF must run on the iGPU via Vulkan.

## Why a source build
The distro packages (`libggml0`, `/usr/bin/llama-server`) load only `libggml-cpu*` and
`libggml-hip` — **no `libggml-vulkan.so` is installed system-wide**, so the packaged
server can never use Vulkan. Build from source with the Vulkan backend enabled:

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/build/src/llama.cpp
cd ~/build/src/llama.cpp
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_HIP=OFF \
  -DGGML_CUDA=OFF -DGGML_BACKEND_DL=OFF -DLLAMA_BUILD_SERVER=ON
cmake --build build --target llama-server llama-cli -j"$(nproc)"
# run binaries FROM build/bin — libggml-vulkan.so is resolved next to the executable
```
With HIP off, Vulkan is the only GPU backend and is picked automatically by `-ngl`.

## Memory model (UMA — read this before sizing context)
Radeon 780M carves VRAM out of system RAM (measured: 7880 MiB carve-out; same pool for
Vulkan). **VRAM and free RAM are one budget — never add them.** Budget =
weights + KV cache + activations.

KV cache size (q8) ≈ 2 × layers × kv_heads × head_dim × n_ctx bytes. For
deepseek-coder-6.7b (32 layers, 32 kv heads, head_dim 128): ≈ 0.26 MB/token.

| Model | Weights (Q4_K_M) | KV q8 | total | fits 7.88 GB carve-out? |
|---|---|---|---|---|
| deepseek-coder 6.7b, ctx 12288 | 3.8 GB | 3.2 GB | 7.0 GB | yes |
| deepseek-coder 6.7b, ctx 16384 | 3.8 GB | 4.3 GB | 8.1 GB | **no — fit fails** |

Rules:
- If weights + KV > device memory, the loader aborts with
  `failed to create llama_context` / `common_fit_params ... fit to free device memory`.
  Shrink `-c`, not just `-ngl`.
- Do NOT push KV into system RAM (`-nkvo`) on a 15 GB shared box: KV 4.3 GB + weights +
  the rest of the desktop OOM-kills the server (SIGKILL, exit 137). Keep KV on the GPU
  and size the context to fit.

## Server flags that work on this build
```bash
llama-server -m <model>.gguf -c 12288 -ctk q8_0 -ctv q8_0 -ngl 99 -fa on \
  --host 127.0.0.1 --port 8081
```
- `-ctk q8_0 -ctv q8_0` — the KV-quant flags are named this way; `--kv-type` does NOT
  exist in this build and aborts with `invalid argument`.
- `-fa on` is **required** with a quantized V cache: `-fa off` + `-ctv q8_0` aborts with
  `quantized V cache requires flash_attn to be enabled`.
- `-fa on` may log that Flash Attention falls back to CPU for some ops on Vulkan —
  harmless, generation still runs on GPU.

## Ready launcher + verification
- Launcher: `~/build/bin/llama-vulkan.sh` (model path, flags, port 8081 baked in).
- Start it persistent (background with persist_on_release, or a systemd user unit).
- Verify beyond `/health` (green health ≠ working model): POST one
  `/v1/chat/completions` and check it returns real content with usage numbers —
  measured ~17 tok/s for 6.7b Q4_K_M on this iGPU.
- Kill/restart by PID from `ss -tlnp`, never `pkill -f` (the pattern matches your own
  shell's command line and SIGTERMs the session) — see `local-endpoint-agent-integration`.

## Model source
GGUFs from the HF hub cache, e.g.
`~/.cache/huggingface/hub/models--TheBloke--deepseek-coder-6.7B-instruct-GGUF/snapshots/<hash>/deepseek-coder-6.7b-instruct.Q4_K_M.gguf`
— resolve the snapshot path with `ls`; the symlink must dereference to a ~3.8 GB file.
