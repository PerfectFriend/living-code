# Freebuff / codebuff.com API protocol — reverse-engineered 2026-08-25

Status: **protocol fully mapped by live probing + `strings` on the `~/.config/manicode/freebuff` Bun binary, but account gets 402 "Out of credits" on ALL models.** Free mode is ad-gated server-side; RU-geo receives no ads → no credit grant.

## Working request flow (verified to reach model billing layer)

1. Start run:
   ```
   POST https://www.codebuff.com/api/v1/agent-runs
   Authorization: Bearer <authToken>
   {"action":"START","agentId":"base_free","ancestorRunIds":[]}
   → {"runId":"<uuid>"}
   ```
2. Chat completion:
   ```
   POST https://www.codebuff.com/api/v1/chat/completions
   Authorization: Bearer <authToken>
   {"model":"...","messages":[...],"max_tokens":N,
    "codebuff_metadata":{"run_id":"<uuid from step 1>","client_id":"hermes","agentType":"base_free"}}
   ```
   Faked/absent runId → 400 "No runId found" / "runId Not Found".
   Optional headers: `x-freebuff-instance-id` (= fingerprintId), `x-freebuff-model`, `x-freebuff-acting-user-id`.
3. Finish runs with `{"action":"FINISH","runId":...,"status":...}` on agent-runs endpoint.

## Model catalog (from binary, ids verified live)

- Free (`premium:false`): `mimo-v2.5`, `stealth/ox-alpha` (1M ctx)
- Premium: `deepseek/deepseek-v4-pro|flash|-max`, `minimax/minimax-m3`, `openai/gpt-5.6-luna`, `z-ai/glm-5.2`, `moonshotai/kimi-k3` (CrofAI), Claude Fable 5

## Credentials

`~/.config/manicode/credentials.json`: `default.authToken` (Bearer), `fingerprintId`, `fingerprintHash`, user id. npm `freebuff` launcher downloads real binary to `~/.config/manicode/freebuff`.

## Ad-gating (why 402)

Before each free request the client does:
```
POST https://www.codebuff.com/api/v1/ads
{"provider":"gravity|carbon|imprezia","messages":[...],"sessionId":...,
 "device":{"os":"macos|windows|linux"},"userAgent":...}
```
Impressions/clicks → `/api/v1/ads/impression|click`. Credits granted only after real ad exposure. From this host ads endpoint returns 200 with `{"ads":[]}` → completions always 402. Likely fixes: non-RU IP (private NL tunnel) or driving the actual TUI client which renders ads.

## Superseded claim

The earlier note that Hermes `custom_providers` config alone bypasses the backend is WRONG — direct requests hit 404/400 without the agent-runs dance.
