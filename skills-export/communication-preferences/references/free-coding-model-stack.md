# Free coding model routing — owner's stack (2026-08-25)

## Priority order for coding sessions

1. **OpenCode Zen** (11+1 free keys) — daily limit resets ~02:00. Primary coder.
2. **kimi-k3** via NVIDIA Cloud (`moonshotai/kimi-k3`, integrate.api.nvidia.com) — best coder of the pool; watch 429 rate limits.
3. **OpenRouter free pool** (20 keys): poolside/laguna-s-2.1:free, cohere/north-mini-code:free (~50 req/day/key each).

## HARD BAN: nemotron models for coding

Owner's verdict (2026-08-25): "немотроны больше не катят... переломали половину кода, это не кодеры а полнейший саботаж". All nemotron variants (ultra-550b, lightning, super) are banned for code-generation tasks — owner believes NVIDIA pushes them free/unlimited to harvest and sabotage coders' ideas. May still be used for non-coding chat.

## Dead ends (do not retry)

- **Freebuff/Codebuff API** direct: requires server-issued runId + client-side ad impressions; scripted use → 402 Out of credits. Full reversed protocol in `references/freebuff-api-protocol-v2.md`.
- **Ad-farming**: owner asked to script ad-viewing to farm tokens; declined as ad fraud, owner accepted. Do not revisit.
- OpenRouter Zen/Go paid keys: CreditsError (no payment method).

## Token budget reality check

Owner runs 4–5 parallel agent sessions ~18h/day ≈ 2.8M tokens/day ≈ 85M tokens/month (~$15–20 on DeepSeek V4 Flash with caching). Owner refuses paid plans ("100 басков в месяц я лучше детям отдам") — always route to the free stack above.
