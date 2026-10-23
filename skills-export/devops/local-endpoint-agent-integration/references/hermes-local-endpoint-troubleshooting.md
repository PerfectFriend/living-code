# Hermes + local endpoint troubleshooting — config internals and decision table

Depth for the diagnostic/procedure in SKILL.md. Verified against Hermes v0.21.5 and a
Vulkan llama.cpp b11222 build.

## Where provider config is actually resolved

Three separate layers, and confusing them is the source of most wasted debugging:

1. `hermes_cli/config_providers.py::get_compatible_custom_providers(cfg)` — parses the
   `providers:` block into normalized entries. **Required keys: `base_url`, `name`.**
2. `_normalize_custom_provider_entry()` — drops anything outside the known-key
   allowlist. Silently: a misspelled or unsupported key disappears with no error.
   Recognised timing keys include `context_length`, `rate_limit_delay`,
   `request_timeout_seconds`, `stale_timeout_seconds`.
3. `hermes_cli/timeouts.py` — reads `request_timeout_seconds` / `stale_timeout_seconds`
   **directly from config.yaml**, not from the normalized entry.

Layer 3 is the trap: reading a timeout back off the normalized provider entry returns
`None` even when the config is correct, which looks like the key was ignored when it
was not. Always verify via the resolver:

```python
from hermes_cli.timeouts import get_provider_request_timeout, get_provider_stale_timeout
get_provider_request_timeout("<provider>", "<model>")   # -> 900.0
```

Resolution order (from `run_agent.py`): per-model `timeout_seconds` > provider
`request_timeout_seconds` > `HERMES_API_TIMEOUT` env > 1800 s default. Stale timeout
resolves per-model first, then provider-wide, then `HERMES_API_CALL_STALE_TIMEOUT`, then
a reasoning floor, then 90 s.

## No built-in llama.cpp provider

`hermes_cli/models_local.py` ships helpers for **Ollama** and **LM Studio** only. A raw
llama.cpp endpoint must go through the generic custom-provider path — there is no
`provider: llamacpp` shortcut, and `hermes chat --model <id> -m llamacpp` will not do
what a naive reading suggests. Use `-m <model-id> --provider <name>` explicitly.

## Diagnostic decision table

| What you observe | Where it failed | Next step |
|---|---|---|
| Your turn is ABSENT from the server log | Hermes never sent it | Check `compression.compressor_model`, then timeouts, then overflow shrink |
| Server log shows the prompt, then a 4xx | Payload rejected | Verify `usage.prompt_tokens`; check context limit and that `tools` are well-formed |
| Server log shows full prompt eval, then silence | Generation stalled / slot contention | Check VRAM headroom, number of parallel slots, swap pressure |
| `didn't respond in time on any of 3 attempts` | Timeout fired on a slow-but-healthy server | Raise `request_timeout_seconds` / `stale_timeout_seconds` |
| Server fine in curl, dead via Hermes, small prompt works, large prompt fails instantly | Compression path | `compression.compressor_model` points at a dead model |
| Repeats attempts then surrenders when server is stopped | No fallback chain configured | Configure `fallback_model` explicitly if desired |

## `compression` settings that matter

```
threshold: 0.5              # fraction of context; triggers compression
compressor_model: <id>      # resolved through its OWN provider
target_ratio: 0.2           # shrink target after compression
max_attempts: 3
```

`compressor_model` is a bare model id resolved independently of the turn's provider. A
stale entry here (a removed local model, a deleted provider) breaks only the large-prompt
path, which is exactly why it looks like a context-length problem instead of a
configuration problem.

## Server-side flags that change behaviour

- **Do not use `--mlock`** with a large context. Under memory pressure the process gets
  `SIGSTOP`-like behaviour: requests queue in the accept slot and never complete, so
  `/health` hangs while `ss` still shows `LISTEN`. The symptom reads as "server
  unresponsive" while the port is open — check for mlock before anything else.
- **Verify every flag against `<binary> --help`.** An unsupported flag aborts the whole
  launch: exit non-zero, no port opens, cause visible only in the log.
- `--flash-attn on` plus `--cache-type-k q8_0 --cache-type-v q8_0` materially reduces
  KV-cache memory, which is what makes a large context fit alongside full GPU offload.
- Read VRAM from the iGPU's real sysfs node, not a hardcoded card index:
  `/sys/class/drm/card*/device/mem_info_vram_total`. The iGPU is not always `card0`.
- `--parallel` slots share one `-c` context — more slots means less effective context
  each, and concurrent slow requests compound.

## Tool-calling verification that means something

```python
# send a real tools array; assert on the response shape
tools = [{"type": "function", "function": {
    "name": "read_file", "description": "...",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"]}}}]
r = client.chat.completions.create(model=..., messages=[...], tools=tools)
assert r.choices[0].finish_reason == "tool_calls"
```

Then feed the result back as a `tool` message and confirm the final answer uses it. A
single-step tool_call proves dispatch, not the agent loop.

Some models return their thinking in a separate `reasoning_content` field rather than
`content`; when `content` comes back empty, inspect `reasoning_content` before assuming
the model failed or the context was truncated.