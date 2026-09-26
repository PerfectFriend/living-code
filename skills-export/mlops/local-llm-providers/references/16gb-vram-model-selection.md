# Model Selection for 16GB VRAM with 64k+ Context

## Session Context (2026-08-19)

User needed a coder model that:
- Fits in 16GB VRAM (AMD 780M unified memory)
- Has **native 64k+ context** (not just YaRN-extended)
- Excels at Ubuntu/system administration, bash, Docker, k8s, multi-language coding
- Available on Hugging Face / Ollama

---

## Top Candidates (August 2026)

| Model | Arch | Native Context | Q4_K_M VRAM | License | Ollama Tag | Notes |
|-------|------|----------------|-------------|---------|------------|-------|
| **DeepSeek-Coder-V2-Lite 16B** | MoE (16B/2.4B active) | **160k** | **~9-10 GB** | MIT | `deepseek-coder-v2:16b` | **Best overall** — 160k native, MoE efficiency |
| Qwen3-Coder 14B | Dense | 128k | ~8-9 GB | Apache 2.0 | Coming soon (unsloth) | Newer, better agentic coding |
| Qwen2.5-Coder 14B | Dense | 32k → 128k (YaRN) | ~9 GB | Apache 2.0 | `qwen2.5-coder:14b` | YaRN extension, quality degrades at tail |
| Codestral 22B v0.1 | Dense | **256k** | ~13.3 GB | Apache 2.0 | `codestral:22b` | Tight on 16GB, less headroom for KV cache |

---

## Deep Dive: DeepSeek-Coder-V2-Lite 16B (Recommended)

### Why it wins for 16GB + 64k+ context:
- **Native 160k context** — Ollama tag shows `160K context window` (not extended)
- **MoE efficiency** — 2.4B active params = faster inference than dense 14B
- **VRAM** — Q4_K_M ~9.1 GB model + ~3.7 GB KV cache (160k) = ~13 GB total, 3 GB headroom
- **Code quality** — ≈ GPT-4-Turbo on HumanEval/MBPP
- **Languages** — 338 programming languages
- **Sysadmin knowledge** — Trained on 6T tokens including repos, knows bash, systemd, Docker, k8s, apt, nginx
- **License** — MIT (commercial OK)
- **Ollama** — `ollama pull deepseek-coder-v2:16b` works out of the box

### VRAM Breakdown (AMD 780M, 24GB unified):
```
Model weights (Q4_K_M):     ~9.1 GB
KV cache (64k context):     ~1.5 GB
KV cache (128k context):    ~3.0 GB
KV cache (160k context):    ~3.7 GB
Context overhead:           ~0.5 GB
──────────────────────────────
Total (64k):               ~11.1 GB  ✅ comfortable
Total (160k):              ~13.3 GB  ✅ fits with headroom
```

---

## Installation & Hermes Config

```bash
# 1. Pull model
ollama pull deepseek-coder-v2:16b

# 2. Verify context
ollama run deepseek-coder-v2:16b "echo test"
```

```yaml
# ~/.hermes/config.yaml
model:
  provider: ollamacustom
  base_url: http://localhost:11434/v1
  default: deepseek-coder-v2:16b

providers:
  ollamacustom:
    name: Ollama
    base_url: http://localhost:11434/v1
    model: deepseek-coder-v2:16b
    discover_models: false
    models:
      deepseek-coder-v2:16b:
        context_length: 160000   # Native 160k!
        thinking: false
    context_length: 160000

auxiliary:
  compression:
    model: deepseek-coder-v2:16b
    base_url: http://localhost:11434/v1
    context_length: 160000

models:
  - deepseek-coder-v2:16b
```

---

## Quick Comparison Commands

```bash
# Check available context windows in Ollama library
curl -s https://ollama.com/library/deepseek-coder-v2/tags | grep -i context
curl -s https://ollama.com/library/qwen2.5-coder/tags | grep -i context
curl -s https://ollama.com/library/codestral/tags | grep -i context

# VRAM calculators (external)
# https://huggingface.co/spaces/NyxKrage/LLM-Model-VRAM-Calculator
# https://willitrunai.com/models/<model-name>

# List local models with context
ollama list
ollama show deepseek-coder-v2:16b | grep -i context
```

---

## Decision Matrix

| Priority | Choose |
|----------|--------|
| **Max context + VRAM efficiency** | DeepSeek-Coder-V2-Lite 16B |
| **Newest architecture, agentic coding** | Qwen3-Coder 14B (when available) |
| **Proven dense model, Apache 2.0** | Qwen2.5-Coder 14B (with YaRN 128k) |
| **Max native context, can spare VRAM** | Codestral 22B (256k native) |

---

## Pitfalls to Avoid

1. **Don't trust "128k" on Ollama library tags blindly** — many show 32k base with YaRN extension. Check `ollama show <model>` for actual `num_ctx`.
2. **MoE models need more system RAM** for expert weights — 24GB unified covers this, 16GB dedicated VRAM might not.
3. **KV cache scales linearly with context** — 160k context needs ~3.7GB KV cache at Q4_K_M. Budget for it.
4. **Thinking parameter** — Must set `thinking: false` in Hermes for DeepSeek/Qwen models that don't support thinking blocks.
5. **Custom models via Modelfile** — Use `PARAMETER num_ctx 65536` for extended context, but prefer native long-context models.

---

## References

- [Ollama DeepSeek-Coder-V2 tags](https://ollama.com/library/deepseek-coder-v2/tags) — shows 160K context window
- [Ollama Qwen2.5-Coder tags](https://ollama.com/library/qwen2.5-coder/tags) — shows 32K context window
- [Unsloth Qwen 2.5 Coder collection](https://huggingface.co/collections/unsloth/qwen-25-coder) — 128k YaRN GGUFs
- [DeepSeek-Coder-V2 GitHub](https://github.com/deepseek-ai/DeepSeek-Coder-V2) — MoE architecture details
- [willitrunai VRAM calculator](https://willitrunai.com/models/deepseek-coder-v2-16b) — verified Q4_K_M ~9.8GB