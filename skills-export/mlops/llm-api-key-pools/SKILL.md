---
name: llm-api-key-pools
description: "Manage LLM API key pools and rotation via hermes auth."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [api-keys, rotation, credential-pools, hermes-auth, llm-providers, rate-limits]
    related_skills: [hermes-agent, local-ai-stack]
---

# LLM API Key Pools & Rotation (hermes auth)

Manage many provider API keys so Hermes rotates them automatically when limits are exhausted. Hermes supports two layers: **credential pools** per provider (multiple keys, auto-rotation on 429) and a **fallback provider chain** (switch provider when all keys die). Both are CLI-driven.

## Commands

```bash
# Add a key to a provider's pool (rotates automatically on 429/rate-limit)
hermes auth add <provider> --type api-key --api-key <KEY> --label <label>

hermes auth list                  # pools + which key is active (←)
hermes auth status <provider>     # logged-in state
hermes auth remove <provider> <index|id|label>   # NOTE: positional, no --index flag
hermes auth reset <provider>      # clear exhaustion status (e.g. after quota refill)

# Fallback provider chain (tried in order when primary fails)
hermes fallback list
hermes fallback add               # interactive picker only — no CLI args
hermes fallback remove
```

Pitfalls:
- `hermes auth remove` takes the target POSITIONALLY (`hermes auth remove openrouter 3`) — `--index` is rejected.
- `hermes fallback add` is interactive-only (a picker); you cannot script it — plan for a terminal session.
- Some providers are NOT registered in `hermes auth` (e.g. `groq`, `openai`, `custom`) → `Unknown provider`. Register them via config aliases instead: `hermes config set model.aliases.<name>.model/provider/base_url`, and put the key in `.env` (e.g. `GROQ_API_KEY=`, `OPENAI_API_KEY=`).

## ⚠️ Key validation — GET /models 200 is NOT proof of validity

Learned the hard way (2026-08): several providers return HTTP 200 for `GET /v1/models` even with a **wrong/foreign key**:

- `api.opencode.ai/v1/models` → 200 with a `"Not Found"` HTML/JSON body.
- OpenRouter `GET /v1/models` → 200 without requiring auth at all.
- So a 200 on the models endpoint proves nothing. **Always validate with a real `POST /v1/chat/completions`** (small max_tokens) and require 200 + a completion, or an explicit quota error body.
- 200 with an EMPTY `data: []` is also not proof of a bad key: some aggregators scope the catalog to the key's plan, so a valid key on a free / zero-allowance plan lists zero models. Read the completion probe's error code to settle it: 401 = missing/invalid key; 403 `model_not_in_plan` = valid key, model above the plan (message names plan + account); 404 `model_not_found` = unknown/retired id; 200 + completion = good. For plan-gated aggregators, `GET /v1/usage` reports plan/allowance/remaining.

⚠️ **config.yaml `model.base_url` vs provider mismatch = phantom 401s**: if `model.base_url` points at a DIFFERENT provider than the pool (e.g. `provider: nvidia` but `base_url: https://openrouter.ai/api/v1`), every fresh session first hits the wrong endpoint with the pool key → 401 → the pool marks the (healthy) key `exhausted` and rotates. All 7 nvidia keys looked "auth failed (401)" in `hermes auth list` while live probes returned 200. Fix: align `model.base_url` with the pool's real endpoint (`hermes config set model.base_url https://integrate.api.nvidia.com/v1`).

⚠️ **Stale statuses / gateway memory**: the running gateway (`hermes gateway run`) holds the credential pool in memory and rewrites `auth.json` — CLI `auth remove/reset` edits are clobbered until the gateway restarts. Restart from OUTSIDE the gateway process (blocked from inside: SIGTERM propagates). Windows: `schtasks /create /tn RestartGW /tr "...hermes.exe gateway restart" /sc once /st HH:MM /f`.

Watchdog: `scripts/key_watchdog.py` probes all pool keys (browser UA, retry on timeout), auto-resets stale statuses, reports dead/duplicate/quota keys; run via cron `no_agent` (silent when healthy).

Quick probe:
```bash
curl -s -o /dev/null -w "%{http_code}" --max-time 20 \
  https://<base_url>/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0" \
  -d '{"model":"<known-model>","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'
```

PITFALL (found 2026-08): Cloudflare-fronted endpoints (opencode.ai/zen, groq) return **403 `error code: 1010` to clients with a non-browser User-Agent** (Python-urllib default; curl may be fine but add `-A` anyway). All 12 zen keys showed 403 in a batch probe until a browser UA was added — always send one. Also: `hermes auth list` statuses can be stale — 7 nvidia keys flagged `auth failed (401)`/`rate-limited` there all returned 200 on a live probe.

## Key format → provider map (from real sessions)

| Prefix / shape | Provider | Base URL |
|---|---|---|
| `nvapi-...` | nvidia | https://integrate.api.nvidia.com/v1 |
| `sk-...` (long) | **opencode-zen** (NOT openrouter!) | https://opencode.ai/zen/v1 |
| `gsk_...` | groq | https://api.groq.com/openai/v1 (not in hermes auth — use alias) |
| `sk-proj-...` | openai | https://api.openai.com/v1 (not in hermes auth) |
| `AQ.Ab8...` | google gemini (AI Studio) | https://generativelanguage.googleapis.com |
| JWT (`eyJ...`) | kilocode | https://api.kilo.ai/api/gateway |
| `sk-or-...` | openrouter | https://openrouter.ai/api/v1 |
| `apx_live-...` | apmix — custom `providers.apmix` slug, key in .env | https://api.apmix.ai/v1 |

- opencode-zen provider aliases: `opencode`, `zen` (so the *session provider* "opencode" IS the opencode-zen pool).

⚠️ **The two alias maps point in OPPOSITE directions — do not "rename" the pool toward what config says.** `hermes_cli.providers.ALIASES` (providers.py `_ALIAS_GROUPS`) maps `"opencode-zen" -> "opencode"` (canonical = `opencode`), but `_plugin_aliases()` maps `'opencode' -> 'opencode-zen'`. The runtime request path uses the PLUGIN map, so:
- `config.yaml` may say `model.provider: opencode` while `auth.json` keys the pool `"opencode-zen"`, and that is CORRECT, not a stale leftover.
- `load_pool("opencode")` returns an empty pool (`has_credentials=False`); `load_pool("opencode-zen")` returns the real 12 entries. Check with `read_credential_pool(<name>)` row counts before concluding a pool is empty.
- `credential_pool_matches_provider("opencode-zen", "opencode")` is **False** — it only special-cases custom `providers.<key>` slugs, so never assume alias-equality between a pool key and a runtime provider.
- `resolve_runtime_pool_key("opencode", ...)` returns `opencode` (no alias applied); it is used on the fallback-reactivation path, NOT for normal request auth. Don't infer the auth pool from its output.
To see which pool a live session really uses: `hermes auth list` (pool names) and the runtime's `provider:` line — the runtime reports the plugin-mapped name.
- A key can pass the models-200 check on MULTIPLE providers — that's the trap. e.g. `sk-` opencode keys returned 200 on openrouter's unauthenticated models endpoint → they were wrongly pooled there first; the chat-completions probe (401) exposed it, then the pool had to be cleaned.

## Capacity planning (how many agents can run 24/7)

Rough per-key free-tier throughput (verify with a burst test — N sequential chat-completions, count 429s):
- nvidia NIM: ~40 RPM, ~1000 req/day per key (429s appear fast under load)
- opencode-zen: softer limits (25/25 burst OK)
- groq: ~30 RPM, ~14,400 req/day
- gemini (AI Studio): ~1500 req/day per account

Budget: an always-busy subagent ≈ 3000–5000 req/day. So `nvidia×6 + zen×12 + groq×1` ≈ 18–28k req/day ≈ **3–5 concurrent agents**, or ~8–10 with a gemini multi-account pool.

## Registering a custom provider (the `providers.<slug>` route)

Primary pattern for any OpenAI-compatible endpoint that is not a built-in `hermes auth` provider — use it when the user wants a whole provider usable as `<slug>/<model-id>`:

```bash
# 1. Key into ~/.hermes/.env (secrets belong there, never config.yaml), e.g.:
#    APMIX_API_KEY=apx_live_...
#    PITFALL: ~/.hermes/.env is a protected credential store — read_file AND patch refuse
#    it; only terminal can write it, and a terminal write/append triggers an approval gate.
#    Wait for the user's approval honestly — never bypass it or rephrase around it.
#    Replace a key: sed -i 's/^APMIX_API_KEY=.*/APMIX_API_KEY=<new>/' ~/.hermes/.env  (same gate)
# 2. Provider entry — `hermes config set` merges dotted keys into the nested dict
#    (_set_nested) without clobbering sibling providers; grep the section afterwards to verify:
hermes config set providers.apmix.name "APMix"
hermes config set providers.apmix.base_url "https://api.apmix.ai/v1"
hermes config set providers.apmix.key_env "APMIX_API_KEY"
hermes config set providers.apmix.api_mode "chat_completions"
hermes config set providers.apmix.model "<default-model-id>"
# 3. Use as apmix/<model-id>: /model apmix/... in a session, or hermes -m <id> --provider apmix
# 4. Verify the wiring end-to-end:
hermes chat -q "ping" -m <model-id> --provider apmix
#    The provider's OWN response in the output proves base_url + key_env resolved:
#    a 403 model_not_in_plan coming FROM the provider means the request reached it WITH the key.
```

Legacy alternative for pinning ONE model: `model.aliases`. Write the alias as a full nested object in ONE config edit — setting `.base_url` after a short-form `"provider/model"` string overwrote the whole alias in one session; re-add `.model`/`.provider` afterwards.

```bash
hermes config set model.aliases.groq-llama.model "llama-3.3-70b-versatile"
hermes config set model.aliases.groq-llama.provider "custom"
hermes config set model.aliases.groq-llama.base_url "https://api.groq.com/openai/v1"
# use via /model groq-llama (CLI or Telegram)
```

See `references/provider-key-notes.md` for validated endpoints and per-provider quirks.
