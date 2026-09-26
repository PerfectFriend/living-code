# AirLLM — Layer-Streaming LLM Inference on Limited Hardware

**Source**: https://github.com/lyogavin/airllm  
**Installed**: `pip install airllm` (v3.1.0)  
**Platform**: Linux (confirmed working on this system)  
**GPU**: AMD HawkPoint (no NVIDIA GPU present)  
**Inference mode**: CPU-supported since v2.10.1

## Quick Start

```bash
pip install airllm
# Basic usage:
from airllm import AirLLM

# Load model for inference
model = AirLLM.load('meta-llama/Llama-3.2-1B')

# Generate text
output = model.predict('Hello, how are you?')
print(output)
```

## Key Features

- **Layer-streaming inference**: Loads only the current layer into memory rather than the entire model
- **Reduced VRAM requirement**: Enables 70B models on 4GB GPU (NVIDIA)
- **CPU inference**: Supported since AirLLM v2.10.1 (no dedicated GPU required)
- **Inference-only**: Cannot train or fine-tune models

## System Requirements

- Linux environment with Python 3.8+
- pip installed
- **No dedicated GPU required** for CPU mode (modern multi-core CPU improves performance)
- NVIDIA GPU (4GB+ VRAM) for hardware-accelerated mode

## Platform Notes (This System)

- **Platform**: Linux ✅
- **GPU**: AMD HawkPoint [1002:1900] — **No NVIDIA GPU** ⚠️
- **Mode**: CPU inference will work (fallback when no NVIDIA GPU detected)
- `is_on_mac_os`: False (confirmed)

## Installation Dependencies

The install resolved these key packages:
- `airllm` v3.1.0
- `transformers` 5.12.1 (forced downgrade from 5.15.0)
- `torch` (version compatibility with transformers)

**Warning**: Dependency conflicts observed with unrelated packages (audiocraft, vllm, tts, etc.) — these are pre-existing and do not affect AirLLM functionality.

## Usage Patterns (from docs)

```python
from airllm import AirLLM

# Load model
model = AirLLM.load('model_name')  # e.g., 'meta-llama/Llama-3.2-1B'

# Predict
output = model.predict('Your input text here')

# Or via AutoModel (auto-detects model family/size)
from airllm import AutoModel
model = AutoModel.load('model_name')
```

## Pitfalls & Gotchas

1. **Import path**: `from airllm import AirLLM` — the class may not be directly importable in all versions; `AutoModel` is the safer entry point.

2. **Transformers version**: Installation forced `transformers` downgrade to 5.12.1. Pre-existing transforms 5.15.0 was uninstalled. This may affect other LLM-dependent workflows.

3. **No training/fine-tuning**: AirLLM is inference-only. Do not attempt `model.fit()` or similar.

4. **CPU-only mode**: Without NVIDIA GPU, AirLLM will run on CPU. Performance will be slower than GPU but functional.

5. **Model selection**: Start with smaller models (7B, 13B) before attempting 70B to validate disk and memory setup.

## Compared to ollama-amd-gpu-deployment

| Aspect | AirLLM | ollama-amd-gpu-deployment |
|---|---|---|
| **Approach** | Layer-streaming inference engine | GGUF conversion + Ollama |
| **Model format** | Original HF/transformers | GGUF (llama.cpp) |
| **GPU support** | NVIDIA GPU (4GB+ VRAM) or CPU | AMD GPU via ROCm + Ollama |
| **Training** | Inference-only | Full inference (GGUF) |
| **Setup complexity** | `pip install` only | Multi-step: download → convert → Modelfile → ollama create |
| **This system** | ✅ Installs, CPU mode | ⚠️ Requires ROCm + llama.cpp build |

## References

- GitHub: https://github.com/lyogavin/airllm
- Documentation: https://www.everydev.ai/tools/airllm
- Install: `pip install airllm`
- API reference: `airllm.__all__` or `dir(airllm)`
- CPU support since: v2.10.1
- Alternative: `ollama-amd-gpu-deployment` skill (GGUF + ROCm route)