# Model Assignments — Living Code Pipeline (Updated 2026-08-19)

## Local Inference (Code Generation)
- **Provider:** `llamacpp` (local llama.cpp server on :8081)
- **Model:** `deepseek-coder-v2-16b` (MoE, 16B/2.4B active)
- **Context:** **160,000 tokens** (native)
- **Backend:** Vulkan (RADV/Mesa) on AMD Radeon 780M
- **Throughput:** ~19 tok/s at 160k context
- **Cost:** $0 (local hardware)
- **Used for:** Code generation, refactoring, boilerplate, tests, configs

### llama.cpp Server Config
```bash
# Systemd: /etc/systemd/system/llama-server.service
./llama-server -m /home/thomas/deepseek-coder-v2-16b-Q4_0.gguf \
  -c 160000 -ngl 16 --flash-attn on \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --mlock --no-mmap --split-mode layer --tensor-split 0.6,0.4 \
  --port 8081 --host 0.0.0.0
```

### Performance Benchmarks
| Task | Tokens | Time | Throughput |
|------|--------|------|------------|
| ConfigManager (YAML class) | ~400 | 2.1s | ~19 tok/s |
| AsyncHttpClient (aiohttp + retry) | ~1200 | 69s | ~19 tok/s |
| TicTacToe (minimax, 200 lines) | ~600 | 27-30s | ~18-22 tok/s |

---

## Cloud Inference (Review/Debug/Architecture)
- **Provider:** `nvidia` (NVIDIA NIM via integrate.api.nvidia.com/v1)
- **Key Rotation:** 9 keys auto-managed by Hermes

### Models
| Model | Params | Context | Strengths | Use Case |
|-------|--------|---------|-----------|----------|
| **nemotron-3-ultra-550b-a55b** | 550B | **1,000,000** | SOTA reasoning, security, architecture | Deep code review, security audit, ADR |
| **nemotron-4-340b** | 340B | 128k | Strong coding, faster than ultra | Architecture review, complex debug |
| **nemotron-3.5-lightning-30b-a3b** | 30B MoE (3B act) | 128k | **3-5x faster**, good quality | Fast lint review, PR checks, 80% tasks |

### Routing Rules
- Files > 10k lines → nemotron-3-ultra (1M ctx)
- Security-sensitive → nemotron-3-ultra
- Routine PR review → nemotron-3.5-lightning
- Debug session → nemotron-3-ultra
- Architecture review → nemotron-4-340b

---

## Legacy (Deprecated)
- **Super Model** (`nvidia/nemotron-3-super-120b-a12b`) — replaced by local llama.cpp for generation
- **Lightning Model** (`nvidia/nemotron-3.5-lightning-30b-a3b`) — still used for fast cloud review