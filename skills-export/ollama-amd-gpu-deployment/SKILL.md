---
name: ollama-amd-gpu-deployment
description: Convert HF models to GGUF and deploy on AMD GPU via Ollama.
version: 1.0.0
author: Hermes Agent
---

# Ollama AMD GPU Deployment Skill

## Description
Deploy and run large language models on AMD GPU using Ollama with ROCm support, including model conversion from HuggingFace to GGUF format and notifications via Hermes.

## When to Use
Use this skill when you need to:
- Convert a HuggingFace model (especially NVIDIA Nemotron series) to GGUF format for local inference
- Configure Ollama to utilize AMD GPU via ROCm (HIP) for accelerated inference
- Deploy the model in Ollama with appropriate GPU layer settings
- Send completion notifications via Hermes to a specific Telegram topic

## Prerequisites
- AMD GPU with ROCm support installed
- `ollama` installed and accessible in PATH
- `git` and `python3` available
- Sufficient disk space for model files (typically 20GB+ for large models)
- Hermes configured with Telegram gateway for notifications

## Environment Variables
Set these environment variables before starting Ollama to enable GPU acceleration:
```bash
export HSA_OVERRIDE_GFX_VERSION=gfx1103   # For AMD HawkPoint/iGPU (gfx1103)
export ROCR_VISIBLE_DEVICES=0             # Use first GPU device
export OLLAMA_NUM_GPU_LAYERS=35           # Number of layers to offload to GPU (adjust based on VRAM)
```

## Procedure

### 1. Prepare Model Directory
```bash
mkdir -p /path/to/models/model-name
cd /path/to/models/model-name
```

### 2. Download HuggingFace Model (if not already present)
Use `huggingface_hub` to snapshot download with resume capability:
```bash
python3 -c "
import os
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
from huggingface_hub import snapshot_download
repo_id = 'nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4'
local_dir = '/path/to/models/model-name'
print('Starting/resuming download...')
snapshot_download(repo_id=repo_id, local_dir=local_dir, local_dir_use_symlinks=False, resume_download=True)
print('Download complete.')
"
```

### 3. Verify All Model Files Are Present
Check that all safetensors files are downloaded (52 files for Nemotron Lightning):
```bash
ls *.safetensors | wc -l   # Should be 52
```

### 4. Convert Model to GGUF Format
Build llama.cpp from source for the backend that actually exists on the host. **The apt-installed llama-server has NO Vulkan backend** (`libggml0` ships only `libggml0-backend-hip`), so `/usr/bin/llama-server` can only do ROCm/CPU — if ROCm is broken, that binary is useless. Verified Vulkan build (AMD HawkPoint iGPU, gfx1103):
```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/build/src/llama.cpp
cd ~/build/src/llama.cpp
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_HIP=OFF -DGGML_CUDA=OFF -DGGML_BACKEND_DL=OFF -DLLAMA_BUILD_SERVER=ON
cmake --build build --target llama-server llama-cli -j"$(nproc)"
# binaries + libggml-vulkan.so land in build/bin/ — run from that dir (backend libs are found next to the binary)
```
Attempt `-DGGML_HIP=on` only after ROCm is installed and confirmed working with `rocm-smi`.
Serving flags, VRAM-fit math (UMA: VRAM carve-out and free RAM are ONE budget), and a ready launcher script: see `references/llamacpp-vulkan-serving.md`.

Convert the model to GGUF (example uses q8_0 quantization):
```bash
cd /path/to/llama.cpp/build
./llama-convert-hf-to-gguf.py /path/to/models/model-name --outtype q8_0 --outfile /path/to/models/model-name/model-name.q8_0.gguf
```
Note: The conversion script name may vary; check the llama.cpp directory for the correct converter.

### 5. Set Up Ollama Model
Create a directory for the Ollama model and copy the GGUF file:
```bash
mkdir -p /path/to/ollama/models/model-name
cp /path/to/models/model-name/model-name.q8_0.gguf /path/to/ollama/models/model-name/
```

Create a Modelfile:
```bash
cat > /path/to/ollama/models/model-name/Modelfile << 'EOF'
FROM ./model-name.q8_0.gguf
TEMPLATE """{{ if .System }}<|start_header_id|>system<|end_header_id|>

{{ .System }}<|eot_id|>{{ end }}{{ if .Prompt }}<|start_header_id|>user<|end_header_id|>

{{ .Prompt }}<|eot_id|>{{ end }}<|start_header_id|>assistant<|end_header_id|>

{{ .Response }}<|eot_id|>"""
PARAMETER stop "<|start_header_id|>"
PARAMETER stop "<|end_header_id|>"
PARAMETER stop "<|eot_id|>"
PARAMETER temperature 0.7
PARAMETER top_p 0.9
EOF
```

Create the model in Ollama:
```bash
ollama create model-name -f /path/to/ollama/models/model-name/Modelfile
```

### 6. Test the Model
Run a simple test to verify GPU usage:
```bash
ollama run model-name "Say hello in Russian."
```
Monitor GPU usage with `rocminfo` or system monitoring tools.

### 7. Send Completion Notification via Hermes
After successful deployment, send a notification to your Telegram topic:
```bash
MESSAGE="✅ Model deployment complete\n\n- Model: model-name\n- Format: GGUF q8_0\n- GPU Layers: 35\n- Status: Ready for inference"
hermes send --to telegram:-1004431090317:252 "$MESSAGE"
```
Replace the Telegram chat ID and topic ID with your own.

## Pitfalls & Troubleshooting
- **llama-quantize validation error**: If you encounter `failed to validate GGUF with llama-quantize without compatibility patches`, ensure you are using the correct conversion script from llama.cpp (check for updates).
- **Ollama unknown parameter**: Do not put `num_gpu_layers` in the Modelfile; control GPU layers exclusively via the `OLLAMA_NUM_GPU_LAYERS` environment variable.
- **Build issues**: llama.cpp has switched to CMake; ignore the old Makefile. Use the CMake build instructions above.
- **Insufficient VRAM**: Reduce `OLLAMA_NUM_GPU_LAYERS` if you encounter out-of-memory errors during inference.
- **Model download interruptions**: The `snapshot_download` function with `resume_download=True` will resume interrupted downloads.
- **Hermes send errors**: Use the correct target format: `telegram:-1004431090317:252` (without quotes, with colons separating platform, chat_id, and thread_id).



## 🛡️ Hardware Verification — never assume, always measure

**Critical**: Never assume GPU/VRAM capacity from user claims or high-level summaries. Always verify actual hardware:

| Claim | Verified Reality | Method |
|-------|-----------------|--------|
| AMD 780M VRAM size | **HawkPoint1 iGPU, 8 GiB VRAM carved from system RAM in BIOS (UMA)** — VRAM and free RAM are ONE budget, never add them; read the live value from `/sys/devices/pci0000:00/0000:00:08.1/0000:c4:00.0/mem_info_vram_total` | `lspci -nn -s c4:00.0` + that sysfs file |
| "ROCm, Vulcan active" | **No ROCm, PyTorch CPU-only** | `python -c "import torch; torch.cuda.is_available()"` |
| "AirLLM needs NVIDIA GPU" | **Works on CPU** (v2.10.1+) | `pip install airllm; from airllm import AirLLM` |

**Verification checklist before GPU-accelerated deployment:**
1. `lspci -nn -s <GPU_ADDR>` — confirm actual device ID and VRAM regions
2. `python -c "import torch; print('CUDA:', torch.cuda.is_available())"` — confirm PyTorch sees GPU
3. `rocm-smi` or `radeontop` — confirm ROCm stack visibility
4. `vainfo` or `glxinfo` — confirm graphics acceleration stack
5. Manual VRAM cap check against model size + AirLLM layer-streaming limits

**Anti-pattern**: Taking user/environment summaries at face value without bottom-up hardware verification. This session's core lesson: always cross-check with lspci/pytorch before committing to a deployment path.

**Reference**: See `references/airllm-inference-on-amd.md` for the AirLLM installation + CPU fallback path that was validated during this session.## References
- Ollama documentation: https://github.com/ollama/ollama
- llama.cpp documentation: https://github.com/ggerganov/llama.cpp
- ROCm installation guide: https://rocmdocs.amd.com
- Hermes send command: `hermes send --help`
- **AirLLM**: Layer-streaming LLM inference on limited hardware
  - GitHub: https://github.com/lyogavin/airllm
  - Install: `pip install airllm`
  - CPU inference supported since v2.10.1
  - This skill now references AirLLM as an alternative deployment approach for AMD systems without NVIDIA GPU
- `references/llamacpp-vulkan-serving.md` — verified recipe for serving a GGUF on the AMD iGPU via a from-source Vulkan build of llama.cpp (the apt build lacks the Vulkan backend): build flags, VRAM/KV fit math, server flags, launcher script.

## Author
Created for PX Node project on Saint Mary Liberty Island (stmaria.org)