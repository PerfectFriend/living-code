# Provider key endpoints & quirks (validated 2026-08)

All base URLs are OpenAI-compatible (`/v1/chat/completions`) unless noted.

## nvidia (NIM)
- Base: `https://integrate.api.nvidia.com/v1`
- Key: `nvapi-...`
- `GET /v1/models` returns ~102 models; free tier ~40 RPM / ~1000 req/day per key (429s under burst).
- Include `nvidia/` prefix on model ids where the catalog shows it (`nvidia/llama-3.3-nemotron-super-49b-v1`).

## opencode-zen (the "opencode" provider)
- Base: `https://opencode.ai/zen/v1`
- Key: `sk-...` (long, NOT `sk-or-`)
- Provider aliases in Hermes: `opencode`, `zen`, `opencode_zen`; env var `OPENCODE_ZEN_API_KEY`.
- `GET /v1/models` → 20 models, 6 free incl. `deepseek-v4-flash-free`, `nemotron-3-ultra-free`, `mimo-v2.5-free`, `ling-3.0-flash-free`.
- Free model confirmed working with `"cost": 0` in usage.
- TRAP: `api.opencode.ai/v1/models` (wrong host, no `/zen/`) returns HTTP 200 with a "Not Found" body — does NOT validate keys.

## openrouter
- Base: `https://openrouter.ai/api/v1`
- Key: `sk-or-...`
- TRAP: `GET /v1/models` returns 200 WITHOUT auth — useless for validation. Use chat-completions probe.

## groq
- Base: `https://api.groq.com/openai/v1`
- Key: `gsk_...`
- NOT in `hermes auth` — register via model alias (provider: custom).
- 15 models incl. `llama-3.3-70b-versatile`, `openai/gpt-oss-120b`, `qwen/qwen3.6-27b`, whisper-large-v3 (STT).

## openai
- Base: `https://api.openai.com/v1`
- Key: `sk-proj-...`
- NOT in `hermes auth` — put in `.env` as `OPENAI_API_KEY`.
- 119 models visible; a key with no billing returns `insufficient_quota` 429 on chat-completions even though /models works. Check `{"error":{"code":"insufficient_quota"}}` body.

## google gemini (AI Studio)
- Base: `https://generativelanguage.googleapis.com/v1beta`
- Key: `AQ.Ab8...` (new AI Studio format), passed as `?key=` query param.
- 50 models incl. gemini-2.5-flash, gemini-3-flash/pro previews.

## kilocode
- Base: `https://api.kilo.ai/api/gateway` (NOT api.kilocode.ai — that 404s)
- Key: JWT (`eyJhbGci...`)
- 344 models, 11 free: `nvidia/nemotron-3-ultra-550b-a55b:free`, `openrouter/free` (aggregator), `kilo-auto/free`, stepfun/ling/laguna/cohere free variants.
- Also exposes paid frontier models (claude-opus-5, gpt-5.6-sol) at low rates — useful escape hatch.

## apmix (custom provider, plan-gated aggregator)
- Base: `https://api.apmix.ai/v1`; key `apx_live_...`, sent as `Authorization: Bearer` or `x-api-key`.
- Register: `providers.apmix` in config.yaml (name / base_url / `key_env: APMIX_API_KEY` / api_mode chat_completions / model) + `APMIX_API_KEY` in `~/.hermes/.env`; use as `apmix/<model-id>`.
- `GET /v1/models` is PLAN-SCOPED: a Free-plan key (allowance 0) gets 200 with `data: []`; a wrong key gets 401. Empty list ≠ invalid key — probe a completion: 403 `model_not_in_plan` names the required plan (Starter/Pro/Max) and the account email; 404 `model_not_found` = id outside the catalog.
- `GET /v1/usage` → plan, allowance, used, remaining, key name.
- Catalog (apmix.ai/models — 51 models, vendor-prefixed ids; short ids also accepted): anthropic/claude-* ×12, openai/gpt-* ×9, google/gemini-* ×5, xai/grok-* ×5, zai/glm-* ×4, moonshot/kimi-* ×4, deepseek/* ×3, minimax/* ×2, meta/muse-* ×2, xiaomi/mimo-* ×2, alibaba/qwen* ×2, tencent/hy4-preview ×1. Cheapest entry: `deepseek/deepseek-v4.1-flash` (0.3×, Starter plan).
- Also serves `/v1/responses` and Anthropic-format `/v1/messages` (key in `x-api-key`).

## orcarouter (custom provider, credit-gated aggregator) — validated 2026-11-02
- Base: `https://api.orcarouter.ai/v1`; key `sk-orca-...` (NOT openrouter's `sk-or-`).
- Register: `providers.orcarouter` in config.yaml (name `OrcaRouter` / base_url / `key_env: ORCAROUTER_API_KEY` / api_mode chat_completions / discover_models true / model `orcarouter/auto`) + `ORCAROUTER_API_KEY` in `~/.hermes/.env`; use as `orcarouter/<model-id>` (e.g. `-m orcarouter/auto --provider orcarouter`, `/model orcarouter/fusion-flash`).
- `GET /v1/models` → 200 with 216 models (orcarouter/auto|free|fusion|fusion-flash|fusion-mini|pod + vendor-prefixed ids). 200 here is NOT key validation — the endpoint is public.
- Validation probe: `POST /v1/chat/completions`. Valid key, $0 balance → HTTP 402 `insufficient_user_quota` ("You're out of credits … required_usd"); free models → 402 `free_quota_exhausted` or 429 `free_rate_limited` (free tier requires an established linked GitHub account). 401/403 would mean a bad key. Keep a zero-balance key — it activates on top-up (console/billing).
- Hermes E2E proof: `hermes chat -q ping -m orcarouter/auto --provider orcarouter` reaching the provider's own 402 in the output = base_url + key_env wired correctly.

## Cleaning up a wrongly-populated pool
```bash
hermes auth list                       # find indexes
hermes auth remove openrouter 12       # remove by index, high→low to keep indexes stable
```
