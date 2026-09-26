---
name: huggingface-model-finder
description: Find HF models by VRAM, context, quantization via CLI/API.
---

# Hugging Face Model Finder Skill

## When to Use
- Need models fitting specific VRAM (8/16/24GB)
- Need native 64k/128k/1M context models
- Need GGUF for llama.cpp/ollama
- Compare MoE vs dense for coding

## Prerequisites
- `hf` CLI: `pip install huggingface_hub[cli]`
- Optional HF token: `hf auth login`
- Chrome with CDP on :9222 for browser automation

## Core Commands

### 1. Search Models
```bash
# Coding GGUF models
hf models list --search "qwen2.5-coder" --filter gguf --sort downloads --limit 20 --expand downloads,tags,pipeline_tag,cardData

# DeepSeek Coder V2
hf models list --search "deepseek-coder-v2" --filter gguf --sort downloads --limit 20

# Unsloth 128K
hf models list --search "unsloth qwen2.5-coder" --filter gguf --sort downloads --limit 20

# By params
hf models list --num-parameters min:10B,max:20B --filter gguf --sort downloads

# By provider
hf models list --apps ollama --filter gguf --sort downloads
```

### 2. Get Details
```bash
# Full info with siblings
hf models info bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF --expand cardData,siblings,tags

# File list
hf models list bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF -R --human-readable
```

### 3. Download
```bash
# Specific quant
hf download bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF --include "DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf"

# All GGUFs
hf download unsloth/Qwen2.5-Coder-14B-Instruct-128K-GGUF
```

### 4. Browser Automation (CDP)
```python
from playwright.async_api import async_playwright

async def fetch_model_page(url):
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        page = await browser.new_page()
        await page.goto(url, wait_until='networkidle')
        content = await page.content()
        await browser.close()
        return content

# Start Chrome with CDP:
# /snap/bin/chromium --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-cdp
```

### 5. API Queries
```bash
# Model metadata
curl -s "https://huggingface.co/api/models/deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct" | jq '.tags, .cardData, .safetensors'

# GGUF files
curl -s "https://huggingface.co/api/models/bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF" | jq '.siblings[] | select(.rfilename | endswith(".gguf")) | {file: .rfilename, size: .size}'

# Search
curl -s "https://huggingface.co/api/models?search=qwen2.5-coder&filter=gguf&sort=downloads&direction=-1&limit=20" | jq '.[] | {id: .modelId, downloads: .downloads, tags: .tags}'
```

## VRAM Estimation (Q4_K_M)

| Model | Params | Q4_K_M | +KV(64k) | +KV(128k) | 16GB |
|-------|--------|--------|----------|-----------|------|
| DeepSeek-Coder-V2-Lite | 16B MoE | ~9.1 GB | ~10.6 GB | ~12.1 GB | ✅ |
| Qwen2.5-Coder-14B | 14B | ~9.0 GB | ~10.5 GB | ~12.0 GB | ✅ |
| Qwen2.5-Coder-32B | 32B | ~20 GB | ~21.5 GB | — | ❌ |
| Codestral 22B | 22B | ~13.3 GB | ~14.8 GB | ~16.3 GB | ⚠️ |
| Qwen3-Coder-30B-A3B | 30B MoE | ~17 GB | ~18.5 GB | — | ❌ |

## Top Picks for 16GB + 64k+

### 1. DeepSeek-Coder-V2-Lite 16B — **BEST**
- Native 160k context (not YaRN)
- Q4_K_M: ~9.1 GB + KV
- GPT-4-Turbo coding quality
- MIT-ish license
- Ollama: `ollama pull deepseek-coder-v2:16b` (160K window)
- HF: `bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF` (104k downloads)

### 2. Qwen2.5-Coder-14B Unsloth 128K — **Best Apache 2.0**
- 32k → 128k via YaRN (rope 4.0)
- Q4_K_M: ~9.0 GB + KV
- 92 languages
- Apache 2.0
- HF: `unsloth/Qwen2.5-Coder-14B-Instruct-128K-GGUF` (12k downloads)

### 3. Qwen3-Coder-30B-A3B — **For 24GB+**
- Native 128k+
- Q4_K_M: ~17 GB
- SOTA agentic coding
- Apache 2.0

## Decision Matrix
```
Max context on 16GB → DeepSeek-Coder-V2-Lite 16B (160k native)
Apache 2.0 + 128k → Qwen2.5-Coder-14B Unsloth (YaRN)
Dense model → Qwen2.5-Coder-14B standard
FIM/autocomplete → Codestral 22B (if headroom)
```

## Hermes Integration
```yaml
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
        context_length: 160000
        thinking: false
    context_length: 160000
```

## Quick Aliases
```bash
alias hf-coding='hf models list --search "coder" --filter gguf --sort downloads --limit 20 --expand downloads,tags'
alias hf-128k='hf models list --search "128k" --filter gguf --sort downloads --limit 20'
alias hf-moe='hf models list --search "moe" --filter gguf --sort downloads --limit 20'
alias hf-deepseek='hf models list --search "deepseek-coder" --filter gguf --sort downloads --limit 20'
```

## Troubleshooting

### CDP Failed
```bash
pkill -f "chromium.*remote-debugging-port=9222"
/snap/bin/chromium --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-cdp --no-first-run &
sleep 3
curl http://localhost:9222/json/version
```

### HF CLI Missing
```bash
pip install -U huggingface_hub[cli]
# or
pipx install huggingface_hub[cli]
```

### Rate Limited
```bash
export HF_TOKEN="your_token"
hf auth login
```

## Related Skills
- `llama-cpp` — GGUF inference
- `ollama-amd-gpu-deployment` — AMD ROCm + Ollama
- `local-llm-server-management` — 24/7 llama.cpp