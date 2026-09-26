---
name: hermes-llm-key-management
description: "Manage LLM keys in Hermes: add from file, reset, monitor."
---
# Hermes LLM Key Management

Manage LLM API keys in Hermes: add new keys from a source file, rotate exhausted credentials, and monitor for changes.

## Trigger
You need to keep Hermes' LLM provider credentials up‑to‑date with a source file (e.g. `LLM-API-KEYS.md`) and/or reset rate‑limited keys.

## Steps

### 1. Prepare the source file
- Keep your keys in `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md`.
- Format: one key per line, optionally preceded by a provider section header.
  - Valid key patterns: `nvapi-...` (NVIDIA), `sk-...` (Opencode), `gsk_...` (Groq), `AQ....` (Google AI Studio).
  - Lines containing «redacted: or ellipsis (`...`) are ignored.
  - Empty lines and section headers are allowed for readability.

### 2. Run the monitor script (manual or via cron)
The script `/home/thomas/.hermes/scripts/monitor_llm_keys.sh`:
  - Computes SHA256 of the source file.
  - If the hash changed, parses new keys, adds them via `hermes auth add`.
  - Sends a Telegram report via `hermes send`.
  - Updates stored hash and state files.

To run manually:
```bash
cd /home/thomas/.hermes/scripts && ./monitor_llm_keys.sh
```

### 3. Add keys manually (if you prefer)
```bash
hermes auth add <provider> --api-key <key> --label <label>
```
Example:
```bash
hermes auth add nvidia --api-key nvapi-OWN... --label nvidia-key-test
```

### 4. Reset exhausted (rate‑limited) keys
When a key shows `rate-limited (429)` in `hermes auth list`, reset it:
```bash
hermes auth reset <provider>
```
This clears the exhaustion status for all manual keys of that provider.

### 5. List current credentials
```bash
hermes auth list
```
Look for:
- `api_key env:<NAME>` – keys from environment variables (do not touch).
- `api_key manual` – keys you added; may show `rate-limited (429)` with time left.

### 6. Remove stale or duplicate manual keys
```bash
hermes auth remove <provider> --label <label>
```
You can find the label from the `hermes auth list` output (second token in the line).

## Pitfalls
- **Do not add keys containing «redacted:** or `...`** – the monitor script filters them out, but manual addition will fail or create unusable credentials.
- **Match key format to provider**:  
  - `nvapi-` → `nvidia`  
  - `sk-` → `opencode-zen`  
  - `gsk_` → `openai-api` (label as `groq-api`)  
  - `AQ.` → `openai-api` (label as `google-ai-studio`)
- **Avoid duplicate labels** – if you try to add a key with a label that already exists, Hermes will ignore it or produce an error. Use unique labels (e.g., include a timestamp or hash).
- **Rate‑limited keys still appear as manual** – they remain in the list until you reset the provider.
- **The monitor script expects the source file at a fixed path**; changing the location requires editing the script.
- **Cron job must be active** – verify with `hermes cronjob list`. The job ID for the monitor is something like `b403c3b9b574` (example).

## Verification
After adding keys, run `hermes auth list` and ensure the new keys appear under the correct provider with `api_key manual` and no `rate-limited` status (or with a fresh timer).

## References
- `references/monitor_script.md` – full script with comments.
- `references/llm-keys-format.md` – example of a valid LLM-API-KEYS.md file.
- `templates/llm-keys-template.md` – starter template for the key file.
- `scripts/sync_llm_keys.sh` – copy of the monitor script for reuse.

## Example Workflow
1. Edit `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md` and add new `nvapi-...` or `sk-...` lines.
2. Run the monitor script: `cd /home/thomas/.hermes/scripts && ./monitor_llm_keys.sh`.
3. Check Telegram for a report (if any new keys were added).
4. Run `hermes auth list` to verify the keys are present.
5. If any key shows `rate-limited`, run `hermes auth reset <provider>` to clear it.

## Notes
- The skill assumes you have the Hermes CLI installed and configured with Telegram notifications set up.
- The monitor script is set to run every 6 hours via a cron job (see `hermes cronjob list`).
- Environment‑variable keys (e.g., `NVIDIA_API_KEY`) are managed outside this workflow; do not attempt to add or remove them via `hermes auth`.