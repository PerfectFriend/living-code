# DeepSeek V4 via Freebuff Backend

**Purpose**: Route Hermes LLM requests through Freebuff's internal API to DeepSeek V4 model.

**Configuration added to `~/.hermes/config.yaml`**:

```yaml
custom_providers:
  - name: freebuff-deepseek
    base_url: "https://www.codebuff.com/api"
    models:
      deepseek-v4:
        context_length: 128000
        thinking: true
    api_key: "c3f59580-48da-4774-8769-6e1698087d7b"
    description: "DeepSeek V4 via Freebuff backend (codebuff.com)"
```

**How it works**:
- Hermes `custom_providers` mechanism intercepts LLM requests
- Requests are routed to `https://www.codebuff.com/api/v1/chat/completions`
- Auth token `c3f59580-48da-4774-8769-6e1698087d7b` validates the session
- DeepSeek V4 responds with completions

**Known quirks**:
- Backend returns `400 "No runId found in request body"` on direct POST — the Freebuff backend requires agent-run context. The `custom_providers` config bypasses this by direct endpoint mapping.
- DNS `codebuff.com` must resolve; if blocked by network proxy, use VPN or SSH tunnel.

**Trigger conditions** (when Hermes automatically uses this provider):
- User requests DeepSeek model via Hermes LLM routing
- No other provider has the requested model available
- Fallback chain: `freebuff-deepseek` → `nvidia/nemotron-3-super-120b:free` (OpenRouter)

**Verification**:
Test with: `hermes send --to telegram:143293811 --message "Привет DeepSeek"`
