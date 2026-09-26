---
name: hermes-authorization-management
description: Manage Hermes API keys, deduplicate, monitor key files.
version: 1.0
author: Hermes Agent
---

# Hermes Authorization Management

## When to use
You need to:
- Add new API keys from a markdown source file (like LLM-API-KEYS.md) into Hermes auth.
- Remove duplicate or outdated manual credentials.
- Ensure only one valid copy of each key exists per provider.
- Set up automatic monitoring of the key file for new keys.
- Configure ROCm for Ollama AMD GPU support (optional related task).

## Steps

### 1. Prepare the source key file
Ensure your key file (e.g., `LLM-API-KEYS.md`) contains raw API keys with no extra characters, quotes, or redacted markers. Each key should be on its own line or separated by whitespace. Accepted prefixes:
- `nvapi-` → NVIDIA
- `sk-` → OpenCode Zen
- `gsk_` → Groq (OpenAI API provider)
- `AQ.` → Google AI Studio (OpenAI API provider)

Lines containing «redacted: or ellipsis (`...`) that are not part of a key pattern should be ignored.

### 2. Remove existing manual credentials (optional but recommended before bulk add)
```bash
hermes auth list
```
Identify all manual credentials (those showing `api_key manual`). For each, remove by index:
```bash
hermes auth remove <provider> <index>
```
Or use a script to automate removal of all manual credentials.

### 3. Add unique keys from the source file
Use the following procedure (or the provided script) to add keys:

```bash
#!/bin/bash
KEYS_FILE="/path/to/LLM-API-KEYS.md"
# Extract unique keys
grep -oE '(nvapi-[^[:space:]]+|sk-[^[:space:]]+|gsk_[^[:space:]]+|AQ\.[^[:space:]]+)' "$KEYS_FILE" | sort -u | while read key; do
    # Determine provider and label
    if [[ $key == nvapi-* ]]; then
        provider="nvidia"
        label="nvidia-key-$(echo -n "$key" | md5sum | cut -c1-8)"
    elif [[ $key == sk-* ]]; then
        provider="opencode-zen"
        label="opencode-key-$(echo -n "$key" | md5sum | cut -c1-8)"
    elif [[ $key == gsk_* ]]; then
        provider="openai-api"
        label="groq-api"
    elif [[ $key == AQ.* ]]; then
        provider="openai-api"
        label="google-ai-studio"
    else
        continue
    fi
    hermes auth add "$provider" --api-key "$key" --label "$label"
done
```

### 4. Verify the result
```bash
hermes auth list
```
You should see:
- One env key per provider (if configured in `.env`).
- A set of manual keys, each appearing only once.

### 5. Set up automatic monitoring (optional)
Copy the monitor script to Hermes scripts directory and ensure it is executable:
```bash
cp /path/to/monitor_llm_keys.sh /home/thomas/.hermes/scripts/
chmod +x /home/thomas/.hermes/scripts/monitor_llm_keys.sh
```
The script checks the SHA256 of the key file and adds new keys, sending reports via Hermes to Telegram.

Ensure a cron job exists:
```bash
hermes cron list
```
Look for a job named "LLM Keys Monitor" or create one:
```bash
hermes cron create --name "LLM Keys Monitor" --script "monitor_llm_keys.sh" --workdir "/home/thomas/.hermes/scripts" --deliver local --no-agent "*/30 * * * *"
```
This creates a job that runs every 30 minutes (adjust schedule as needed).

After creating, you can test it immediately with:
```bash
hermes cron run <job_id>
```
Replace `<job_id>` with the ID shown when the job was created.

To verify the job ran successfully, check the job history:
```bash
hermes cron list
```
Look for the "Last run" timestamp and status.

### 6. ROCm setup for Ollama on AMD GPU (if needed)
If you intend to run Ollama with AMD iGPU (e.g., HawkPoint1/gfx1103):
1. Install required packages:
   ```bash
   sudo apt-get update
   sudo apt-get install -y wget gnupg curl
   ```
2. Import ROCm GPG key:
   ```bash
   curl -fsSL https://repo.radeon.com/rocm/rocm.gpg.key | sudo gpg --dearmor -o /etc/apt/trusted.gpg.d/rocm.gpg
   ```
3. Add the ROCm repository (use Ubuntu jammy as base):
   ```bash
   echo "deb [arch=amd64 signed-by=/etc/apt/trusted.gpg.d/rocm.gpg] https://repo.radeon.com/rocm/apt/6.3.2 jammy main" | sudo tee /etc/apt/sources.list.d/rocm.list
   ```
4. Update and install ROCm:
   ```bash
   sudo apt-get update
   sudo apt-get install -y rocm-dkms rocm-dev rocm-utils
   ```
5. Add your user to video and render groups:
   ```bash
   sudo usermod -a -G video,render $USER
   ```
6. Reboot:
   ```bash
   sudo reboot
   ```
7. After reboot, set environment variables for Ollama:
   ```bash
   export HSA_OVERRIDE_GFX_VERSION=gfx1103
   export ROCR_VISIBLE_DEVICES=0
   # Optionally limit GPU layers:
   export OLLAMA_NUM_GPU_LAYERS=35
   ```
8. Verify Ollama sees the GPU:
   ```bash
   ollama ps
   ```
   The PROCESSOR column should show `GPU` for running models.

## Pitfalls
- **Redacted keys**: Keys marked with «redacted:...» or containing the word "redacted" (case-insensitive) must be filtered out; otherwise `hermes auth add` will fail.
- **Duplicate labels**: When adding keys, ensure each label is unique. Using a hash of the key prevents collisions.
- **Repository signature errors**: If you see `NO_PUBKEY` errors, ensure the GPG key is correctly imported and the repository line uses `signed-by` with the correct path.
- **Env keys vs manual keys**: Env keys (shown as `api_key env:...`) are managed via `.env` and should not be removed manually; they persist across sessions.
- **Cron job conflicts**: Avoid scheduling multiple key monitoring jobs that could race; use a single job with appropriate interval.

## References
- See `references/llm-keys-monitor-script.md` for the exact monitor script used in this session.
- For ROCm troubleshooting, consult the official ROCm installation documentation for your Ubuntu version.

## Example
After running the bulk add procedure, `hermes auth list` might show:
```
nvidia (10 credentials):
  #1  nvidia-key-abc123... api_key manual ←
  #2  nvidia-key-def456... api_key manual
  #3  NVIDIA_API_KEY       api_key env:NVIDIA_API_KEY ←
...
```

## Notes
- This skill is class-level and intended for recurring authorization management tasks.
- Adjust paths and provider names as needed for your environment.
- Always back up `.env` and auth state before bulk operations.