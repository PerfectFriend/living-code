# Freebuff/Codebuff API protocol — reverse-engineered 2026-08-25

## STATUS: DEAD for direct Hermes custom_providers use

Old config (`base_url: https://www.codebuff.com/api`) no longer works: chat completions without a server-issued `runId` → `400 "No runId found in request body"`; with one → `402 Out of credits`. Ad-supported free credits are granted only inside their TUI client after real ad impressions.

## Verified protocol

1. Create run: `POST /api/v1/agent-runs`, body `{"action":"START","agentId":"base_free","ancestorRunIds":[]}`, Bearer token from `~/.config/manicode/credentials.json` → returns `{"runId":"<uuid>"}`.
2. Chat: `POST /api/v1/chat/completions`, OpenAI body + `"codebuff_metadata":{"run_id":"<runId>","client_id":"hermes","agentType":"base_free"}`.
3. Headers seen in binary: x-freebuff-instance-id, x-freebuff-model, x-freebuff-acting-user-id, x-freebuff-compact-session.
4. Finish: `/api/v1/agent-runs` with `{"action":"FINISH","runId":...,"status":...}`.

## Model catalog (from strings of ~/.config/manicode/freebuff Bun bundle)

Premium: DeepSeek V4 Pro/Flash/Flash-max, MiniMax M3, GPT-5.6 Luna, GLM 5.2 (referral-gated), Codex-test, Kimi K3, Claude Fable 5.
Free tier: MiMo 2.5 (`mimo/mimo-v2.5`), Ox Alpha (`stealth/ox-alpha`, 1M ctx, "anonymous provider retains prompts").

## Ads-for-credits flow

`POST /api/v1/ads` `{provider:"gravity"|"carbon"|"imprezia", messages, sessionId, device:{os:"macos"|"windows"|"linux"}, userAgent}` then `POST /api/v1/ads/impression` `{impUrl,...}`. Scripted ad calls return `{"ads":[]}` outside the client. ETHICS RULE (owner-agreed): never build scripted ad-viewing/token-farming loops — that is ad fraud; declined in session 2026-08-25.

## Owner's chosen alternatives for free coding models

- OpenCode Zen free keys (daily limit resets ~02:00) — primary.
- NVIDIA Cloud kimi-k3 — best coder of pool (watch 429s).
- OpenRouter free pool: poolside/laguna-s-2.1:free, cohere/north-mini-code:free (~50 req/day/key).
- BANNED for coding per owner: ALL nemotron models ("переломали половину кода" — treated as sabotage; do not route coding tasks to them).
