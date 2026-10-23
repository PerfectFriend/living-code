---
name: local-endpoint-agent-integration
description: Use when wiring a local LLM endpoint into Hermes agents.
version: 1.0.0
author: Hermes Agent
license: MIT
category: devops
tags: [hermes, local-llm, llamacpp, openai-compatible, agents, tool-calling, timeouts]
metadata:
  hermes:
    tags: [hermes, local-llm, llamacpp, openai-compatible, agents, tool-calling, timeouts]
---

# Local endpoint as a Hermes agent backend

Wiring a local OpenAI-compatible server (llama.cpp, vLLM, LM Studio, Lemonade) into
Hermes so agents genuinely run on it. The recurring failure is a gap, not a bug:
**a local endpoint that passes every direct test then breaks the moment a real Hermes
turn runs it.** Direct tests are necessary, never sufficient.

## When to Use

> **On this machine: do not.** Local llama.cpp/Lemonade is a retired subsystem — it is
> banned as a Hermes provider, compressor, or fallback, and must not be launched by cron,
> systemd, login autostart, or an Ollama-compatible shim. A hand-written controller script
> outside Hermes (`/opt/nodebot.py`) may still start/stop it on manual request; that is a
> human tool, not an agent integration, and is out of scope for Hermes cleanup. Compression
> and auxiliary work go to a REMOTE provider (currently `nvidia/nemotron-3.5-lightning-30b-a3b`).
> Everything below is retained as a diagnostic reference for the day someone wires one up
> again deliberately — it is NOT a default path.

- Wiring llama.cpp, vLLM, LM Studio, Lemonade, or any other OpenAI-compatible local
  server in as a Hermes provider so agents can run on it.
- A local model passes `curl`/`/health` but real Hermes turns fail, hang, or time out.
- Adding tool calling or a large context (65536+) to a locally served model.
- Deciding whether a local-provider problem is Hermes-side or server-side.

Not for choosing which GGUF to run, sampling tuning, or GPU offload math — the
llama.cpp performance skills cover those.

## Always-on rules

- **Never propose a local endpoint as a solution to a Hermes problem without asking.**
  On shared-RAM iGPU hardware a local GGUF exhausts VRAM, forces swap, and turns every
  other process into the perceived cause of hangs. Offer a remote provider instead.
- **A green `/health` is a precondition, not a gate.** `curl`, `/health`, and wrapper
  scripts prove the SERVER works and say nothing about Hermes. The task is not done
  until Hermes itself completed a turn on it.
- **Finish with an actual Hermes turn.** `hermes -z "<prompt>" -m <model>
  --provider <provider> --cli` (`-z` is the non-interactive turn; `--cli` forces the
  terminal path). Cover three cases minimum: plain reply, a turn that must CALL A TOOL,
  and a large prompt. A chat reply alone does not prove tool calling works.
- **Real tool calling means a real `tools` field.** Send an actual `tools` array and
  assert `finish_reason == "tool_calls"` with correct arguments. A request without
  `tools` is not a tool-calling test, however it is labelled.
- **Prove the agent returns tool RESULTS, not just that it emits a tool_call.** Run a
  two-step loop (call → feed result back → answer) and check the final answer.
- **Never report a fix as working until the exact failing case passes again.** Re-run
  the original symptom through Hermes after changing config; a change validated only by
  new tests is unverified.
- **Kill local servers by PID, never `pkill -f`.** The pattern matches the invoking
  shell's own command line and kills the session mid-command:
  ```bash
  PID=$(ss -tlnp | grep ':8081' | grep -oP 'pid=\K[0-9]+' | head -1) && kill "$PID"
  ```
- **Verify model output against ground truth using the same counting convention.**
  `wc -l` counts newlines, so a file with no trailing newline reports one fewer line
  than it contains. Check the convention before calling the model's arithmetic wrong.

## Procedure

### 1. Stand up the server and verify it independently
`/health`, then a real `/v1/chat/completions` request. Read the server's own reported
usage numbers — never estimate tokens from character counts, which can be off by ~2x
and turn a valid prompt into a spurious overflow.

### 2. Add the provider to Hermes
Under `providers:` in `~/.hermes/config.yaml`. `base_url` and `name` are REQUIRED;
unknown keys are silently discarded by `_normalize_custom_provider_entry`, so a
misspelled key vanishes with no error at all:

```yaml
providers:
  <name>:
    base_url: http://127.0.0.1:8081    # no /v1 suffix — the client appends it
    name: "<human label>"
    key_env: HERMES_CUSTOM_<NAME>_API_KEY   # key in .env; server may ignore it
    model: <model-id>
    discover_models: false
    context_length: 65536
    request_timeout_seconds: 900      # per attempt
    stale_timeout_seconds: 300        # long-stream keepalive
    rate_limit_delay: 0
    models:
      <model-id>:
        context_length: 65536
```

Backup the config before editing. Set the agent-required context explicitly rather than
trusting discovery, which can advertise a different `n_ctx` than `-c` actually used.

### 3. Confirm Hermes parsed it
```bash
python3 -c "
import sys;sys.path.insert(0,'$HOME/.hermes/hermes-agent')
from hermes_cli.config import load_config
from hermes_cli.config_providers import get_compatible_custom_providers
print([e['provider_key'] for e in get_compatible_custom_providers(load_config())])"
```
Listing the provider proves parsing only — not that requests work.

### 4. Set explicit timeouts for slow local models
Local iGPU generation can run ~13 tok/s, so a full-context prompt legitimately takes
minutes. Without explicit values Hermes applies short defaults and reports a false
timeout (`didn't respond in time on any of 3 attempts`) against a healthy server.
Verify through the resolver, NOT by reading the normalized entry — timeouts are read
straight from config and legitimately show `None` on the normalized copy, so that check
proves nothing:

```bash
python3 -c "
import sys;sys.path.insert(0,'$HOME/.hermes/hermes-agent')
from hermes_cli.timeouts import get_provider_request_timeout
print(get_provider_request_timeout('<provider>','<model>'))"   # expect 900.0
```

### 5. Watch for a dead `compression.compressor_model`
Past `compression.threshold` (default 0.5 of context) Hermes compresses with
`compression.compressor_model`, resolved through its OWN provider. If that reference
points at a model that no longer exists, the compression raises, the turn dies on an
overflow message, and the server never receives anything. Signature symptom: large
prompts fail in ~2s with `This conversation has grown too long for <model> to read, and
Hermes couldn't shrink it enough automatically.` Point it at a live model. When naming a
model on a hosted gateway, use the FULL vendor-prefixed id (`nvidia/nemotron-...`, not
`nemotron-...`) — the bare name returns HTTP 404 while the prefixed one returns 200, so a
404 here means a wrong id, not a missing model. For remote compression models, pass
`enable_thinking: false`, or the model emits English reasoning text that eats `max_tokens`
instead of returning a summary.

### 6. Run the Hermes verification ladder
```bash
hermes -z "Reply with exactly one word: READY" -m <model> --provider <provider> --cli
hermes -z "<question answerable only by reading a file>" -m ... --cli   # tool call
hermes -z "$(cat /tmp/large.txt)" -m ... --cli                         # big prompt
```
Assert the answers against ground truth, not just exit code.

### 7. Make the server survive reboots
A `systemd --user` unit with `Restart=on-failure`, `WantedBy=default.target`, and a
`MemoryMax` ceiling. Verify the flag set against `<binary> --help` FIRST: an
unsupported flag aborts the launch (exit non-zero, no port opens, cause only in the log).

## Diagnosing: curl works, Hermes doesn't

Read the SERVER's own log to decide where the turn died:

```bash
grep -aE 'print_timing|prompt processing|n_tokens' <server log> | tail -20
```

**If the turn you just ran is ABSENT from the log, Hermes never sent it.** The fault is
Hermes-side — compressor, timeout, context overflow — not the model, the GGUF, or the
provider. This one check eliminates most false diagnoses and stops you "fixing" a model
that was never asked anything.

When the server IS reached, verify Hermes' resolved timeout value, then re-check
`compression.compressor_model`.

## Pitfalls

- **Do not conclude the provider is broken from a client-only test.** An OpenAI client
  succeeding with `tools` proves the transport works; it does not prove Hermes' turn
  pipeline works. Those are separate paths.
- **Do not leave VRAM headroom unchecked just because the context is required.** Several
  concurrent slots share one context, so near-limit VRAM turns slow requests into false
  timeouts.
- **Expect no automatic fallback.** A dead local provider surfaces as repeated attempts
  then surrender unless a fallback chain is explicitly configured.

## Supporting files

- `references/hermes-local-endpoint-troubleshooting.md` — config-resolution details,
  verified provider schema, diagnostic decision table.