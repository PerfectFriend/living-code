# Codebuff / Freebuff API Protocol (reverse-engineered 2026-08-25)

Status of the old plan (`deepseek-freebuff-backend.md`): **DEAD**. Direct OpenAI-style calls to
`https://www.codebuff.com/api/v1/chat/completions` return 400 `No runId found in request body`,
and even with a valid runId every model returns **HTTP 402 Out of credits** unless the request
comes from their own TUI client after an ad impression. Do not re-attempt plain custom_providers
wiring against codebuff — it was verified broken end-to-end this session.

## Working protocol (verified by hand)

1. Start an agent run:
   ```
   POST https://www.codebuff.com/api/v1/agent-runs
   Authorization: Bearer <authToken>        # from ~/.config/manicode/credentials.json
   {"action":"START","agentId":"base_free","ancestorRunIds":[]}
   -> {"runId":"<uuid>"}
   ```
   agentIds seen in binary: base, base_free, ask, thinker, planner, reviewer, researcher...

2. Chat completion:
   ```
   POST https://www.codebuff.com/api/v1/chat/completions
   {"model":"deepseek/deepseek-v4-flash",
    "messages":[...],
    "codebuff_metadata":{"run_id":"<runId>","client_id":"anything","agentType":"base_free"}}
   ```
   - `runId` must exist server-side or 400 `runId Not Found`.
   - Optional headers: `x-freebuff-instance-id`, `x-freebuff-model`, `x-freebuff-acting-user-id`,
     `x-freebuff-compact-session`. Not sufficient to bypass credits.
   - Model ids must be catalog names: `deepseek/deepseek-v4-pro|flash|flash-max`,
     `openai/gpt-5.6-luna`, `stealth/ox-alpha`, `z-ai/glm-5.2`, `moonshotai/kimi-k3`, `mimo/mimo-v2.5`.

3. Free tier is ad-funded:
   ```
   POST https://www.codebuff.com/api/v1/ads
   {"provider":"gravity"|"carbon"|"imprezia","messages":[...],"sessionId":"...",
    "device":{"os":"macos"|"windows"|"linux"},"userAgent":"..."}
   -> {"ads":[...]}
   ```
   Credits appear only after real ad impressions recorded via `/api/v1/ads/impression`
   (fields: impUrl, mode, userAgent, os) inside their client. From Spain the ads endpoint
   returns an empty list for scripted calls, so the free path yields 402 regardless of model
   (including premium:false models mimo-v2.5 and stealth/ox-alpha).

## Account facts
- Credentials live at `~/.config/manicode/credentials.json` (default.authToken, fingerprintId,
  fingerprintHash). CLI binary: `~/.config/manicode/freebuff` (bun-compiled, strings-readable).
- `/api/v1/me`, `/api/v1/freebuff/streak` work with bearer token; streak showed unused.
- User decided NOT to farm ads/fraud impressions — declined as ad-network fraud. Do not build
  automation around fake ad views.

## Conclusion
Use codebuff/freebuff only interactively through the official `freebuff` CLI. For Hermes LLM
routing use other providers (nvidia kimi-k3, opencode zen, openrouter free pool).
