---
name: hermes-api-key-rotation
description: Manage API key deduplication and rotation in Hermes auth.
version: 1.0
author: Hermes Agent
---
# Hermes API Key Rotation

Manage deduplication, rotation, and monitoring of API keys in Hermes authorization store.
Includes automated periodic checks for new keys in a source file and cron job setup.

## When to Use
Use when you need to:
- Deduplicate manual API keys in Hermes auth.
- Add unique API keys from a source file (e.g., LLM-API-KEYS.md).
- Set up a recurring cron job to monitor the source file for new keys and automatically add them.
- Ensure environment-based keys are not duplicated as manual entries.

## Step-by-Step Workflow

### 1. List Current Hermes Auth
```bash
hermes auth list
```
Review the output to see existing credentials per provider.

### 2. Remove All Manual Credentials (Optional but Recommended for Clean Deduplication)
> **Pitfall**: Do not remove env credentials (`api_key env:...`) as they are managed via `.env`.
> Use a script to remove only manual entries to avoid breaking env keys.
```bash
# Example script to remove manual credentials (do not run blindly; see pitfalls)
# This removes all manual keys; env keys remain.
hermes auth list | grep "api_key manual" | awk '{print $2}' | while read label; do
  hermes auth remove "$label"
done
```
> **Verification**: After removal, run `hermes auth list` and confirm only env keys (if any) remain.

### 3. Extract Unique Keys from Source File
Parse the source file (e.g., `/home/thomas/Documents/ObsidianVault/LLM-API-KEYS.md`) for valid API key patterns:
- `nvapi-...` → NVIDIA
- `sk-...` → OpenCode Zen
- `gsk_...` → Groq API
- `AQ....` → Google AI Studio

Ignore lines that are empty, comments, or contain redacted placeholders.

### 4. Add Each Unique Key to Hermes
For each extracted key, determine its provider and add it:
```bash
hermes auth add <provider> --api-key <key> --label "llm-key-$(date +%s)"
```
> **Note**: Use a label that includes a timestamp or hash to aid identification.

### 5. Verify Final Auth State
```bash
hermes auth list
```
Confirm that:
- Manual keys are present only for those extracted from the source file.
- Env keys (if any) remain unchanged.
- No duplicate keys exist.

### 6. Set Up Periodic Monitoring Cron Job
Create a cron job that runs a monitoring script every desired interval (e.g., every 30 minutes).

#### a. Prepare Monitoring Script
Use a script like `/home/thomas/.hermes/scripts/monitor_llm_keys.sh` that:
- Computes a hash of the source file.
- Compares with stored hash.
- If changed, extracts new keys and adds them to Hermes.
- Sends notifications via `hermes send` to Telegram (or other configured channel).
- Updates the stored hash and state file.

#### b. Create the Cron Job
```bash
hermes cron create \
  --name "LLM Keys Monitor" \
  --script "/home/thomas/.hermes/scripts/monitor_llm_keys.sh" \
  --workdir "/home/thomas/.hermes/scripts" \
  --deliver local \
  --no-agent \
  "*/30 * * * *"
```
> **Explanation**:
> - `--no-agent`: The script runs directly; its output is delivered as the job result.
> - Schedule `*/30 * * * *`: every 30 minutes.
> - Adjust `--workdir` and `--script` paths as needed.

#### c. Verify Cron Job Creation
```bash
hermes cron list
```
Look for your job in the list, check its `Next run` and `Last run` status.

#### d. Test the Cron Job Manually (Optional)
```bash
hermes cron run <job_id>
```
Replace `<job_id>` with the ID from `hermes cron list`. Check that it runs successfully.

### 7. Monitor and Maintain
- Periodically check `hermes cron list` for job status.
- Review job output via `hermes cron runs <job_id>` or the job's history.
- If the source file format changes, update the monitoring script accordingly.

## Pitfalls & Troubleshooting
- **Do not remove env credentials**: Env keys are identified by `api_key env:...` in `hermes auth list`. Removing them will break provider authentication.
- **Cron schedule syntax**: Use standard cron notation (e.g., `*/30 * * * *` for every 30 minutes). Incorrect syntax will prevent job creation.
- **Script permissions**: Ensure the monitoring script is executable (`chmod +x script.sh`).
- **Key file format changes**: If the source file format evolves, update the parsing logic in the monitoring script.
- **Telegram delivery**: Ensure Telegram bot is configured in Hermes (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_HOME_CHANNEL`, etc.) for notifications to work.
- **Job not found**: When editing or removing a cron job, always list jobs first to get the correct ID; names may not be unique.

## Reference
- Source file format example: see `references/key-file-format.md`
- Example monitoring script: `scripts/monitor_llm_keys.sh` (if provided)

## Related Skills
- `hermes-agent`: For general Hermes configuration and usage.
- `cronjob`: For managing cron jobs in Hermes (if available).

## License
This skill is provided as-is; adapt to your environment and security policies.