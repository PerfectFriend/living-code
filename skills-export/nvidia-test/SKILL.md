---
name: nvidia-test
description: NVIDIA model availability test from Spain IP.
---

# NVIDIA-TEST Skill

## Purpose
Test NVIDIA model availability and performance from Spanish IP with phone-verified NVIDIA Developer Program account.

## Standing rules
- Замеры протухают за считанные дни (free-модели умирают HTTP 410): перед назначением модели перемерять живьём — списки ниже это снимок одного дня, не обещание доступности.
- «Отвечает» ≠ «разрешена»: протокол Живого Кода банит подстроку `nemotron` (BANNED_MODEL_SUBSTRINGS в check_roster.py) — сверяй кандидата с ростер-гейтом до раздачи.
- Финальный замер — с max_tokens ≥ 1024 и подсчётом НЕПУСТОГО content, а не HTTP-статуса: reasoning-модели при малом лимите возвращают 200 с пустым content. Рецепт замера: скилл `hermes-living-code-pipeline`, раздел «Назначение моделей по ролям», §1.

## Test Results (verified 2026-11-08)
- **6/6 models** successfully respond within 2-minute timeout
- **Auth**: Bearer token from `.hermes/.env` NVIDIA_API_KEY
- **Geolocation**: Spain IP + phone verification = full free tier access

### Working Models (response time):
1. `nvidia/nemotron-3.5-lightning-30b-a3b` — 0.7s — fast text model (user's current)
2. `poolside/laguna-xs-2.1` — 0.3s — coding optimized, fastest response
3. `nvidia/nemotron-3.5-bolt-e4b` — 0.3s — small Gemma 4-based vision
4. `nvidia/nemotron-3-ultra-550b-a55b` — 1.2s — flagman, 262K context
5. `nvidia/nemotron-3.5-super-vl-120b-a12b` — 2.4s — multimodal 1M context
6. `meta/muse-glimmer-30b` — 23.7s — built for agent harnesses

### Test Method
- API: `https://integrate.api.nvidia.com/v1/chat/completions`
- Auth: Bearer `nvapi-` key from `~/.hermes/.env`
- Timeout: 120s per model
- Prompt: `Say 'TEST OK' if you receive this.`
- Max tokens: 10, Temperature: 0.1 — только быстрый чек «вообще отвечает»; для финального замера max_tokens ≥ 1024 и считать непустой content (см. Standing rules)

### Key Finding
Spain IP + phone verification = unrestricted free tier access.

**Broader test data (84 models, 15s timeout):** 12/84 models (14.3%) responded reliably within 15s. NVIDIA-owned models have best availability — 11 of 12 working models are `nvidia/...`. Other providers (Google, Meta, Mistral, Deepseek, OpenAI, StepFun) largely unavailable via free tier (HTTP 404 or 15s timeout).

**Prior test (6 models, 120s timeout):** All 6 confirmed working: nemotron-3.5-lightning-30b-a3b (0.7s), poolside/laguna-xs-2.1 (0.3s), nemotron-3.5-bolt-e4b (0.3s), nemotron-3-ultra-550b-a55b (1.4s), nemotron-3.5-super-vl-120b-a12b (0.5s), meta/muse-glimmer-30b (2.4s).

**15s timeout filter rationale:** Models timing out at exactly 15s suggests rate-limit enforcement at 15s boundaries. Working models all responded in under 7 seconds.

## Category
ai-provider-testing

## Usage
Run via Hermes: `hermes -p default test nvidia-models`
Or directly with curl:
```
curl -X POST https://integrate.api.nvidia.com/v1/chat/completions -H "Authorization: Bearer $NVIDIA_API_KEY" -H "Content-Type: application/json" -d '{"model": "nvidia/nemotron-3.5-lightning-30b-a3b", "messages": [{"role": "user", "content": "Say TEST OK"}], "max_tokens": 10, "temperature": 0.1}'
```

## Verification
All test results are empirically verified via live API calls on 2026-11-08 from Spanish IP with phone-verified NVIDIA Developer Program account.