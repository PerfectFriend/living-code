---
name: hermes-cron-group-delivery
description: Configure cron for Telegram group/topic reports in Russian.
---
# Hermes Cron Group Delivery Skill

Configure Hermes cron jobs to send reports to a specific Telegram group/topic, ensure Russian-language reporting, and maintain script wrapper correctness.

## When to Use
When you need to set up or verify that Hermes cron jobs deliver their output to a designated Telegram group/topic (e.g., for logs, reports, alerts) and that all output is in Russian.

## Steps
1. **Identify the target Telegram destination**  
   Use format `telegram:<chat_id>:<topic_id>` for topics, or `telegram:<chat_id>` for general chats.  
   Obtain these IDs from the Telegram client (right-click → Copy link or use `@userinfobot`).

2. **Update cron job delivery**  
   For each cron job that should send reports:  
   ```bash
   hermes cron edit <job_id> --deliver "telegram:<chat_id>:<topic_id>"
   ```
   Replace `<job_id>` with the job’s ID (from `hermes cron list`).

3. **Ensure script wrappers output Russian and deliver files themselves**   
   Edit each wrapper script (typically in `~/.hermes/scripts/wrappers/`) to:
   - Include a prompt reminder:  
     ```bash
     Важно: Всё общение и отчёты должны вестись исключительно на русском языке. Не используй английский.
     ```
   - Deliver the report FROM THE ROLE'S OWN CODE, not via `hermes send` in the cron context — a cron-spawned `hermes send` can lack the token entirely (in this deployment the auditor's send died exactly this way; only the direct Bot API script delivered). Use the direct Bot API sender pattern (`tg_send.py`-style, see `telegram-reporting` skill → `references/file-report-delivery.md`): write MD → send document. `hermes send` is acceptable interactively or as a last-resort fallback.
   - Trigger the next cron job in the pipeline (if using the Living Code Protocol) with `hermes cron run <next_job_id>` after sending.

4. **Verify script permissions**  
   Make sure wrapper scripts are executable:  
   ```bash
   chmod +x /home/thomas/.hermes/scripts/wrappers/*.sh
   ```

5. **Check cron job configuration**  
   Validate that the job’s `deliver` field matches the target:  
   ```bash
   hermes cron list
   ```
   Look for the `Deliver:` column.

6. **Test the pipeline**  
   Run a job manually to confirm delivery:  
   ```bash
   hermes cron run <job_id>
   ```
   Then check the Telegram group/topic for the media attachment (report) and that the next job in the chain is triggered.

## Pitfalls
- **`deliver: 'local'` means the SCHEDULER doesn't deliver — not that nothing is delivered.** Living Code wrappers self-deliver: they export `LIVING_CODE_TELEGRAM="telegram:<chat>:<topic>"` and the engine's digest step posts the MD as a document via the Cathedral Bot API (look for `[telegram] MD-отчёт доставлен` in the run output). So when "reports don't arrive": (1) check the `deliver` field, (2) check the wrapper sets `LIVING_CODE_TELEGRAM` and the run log shows the telegram line, (3) verify the bot credential file `~/.hermes/secrets/cathedral_bot_token` exists and the bot answers a getMe call. Only if all three are healthy, switch `hermes cron edit <job_id> --deliver "telegram:<chat>:<topic>"`. Prove the pipe end-to-end once with a real test document before declaring it broken.
- **Long cron stdout + delivery → media-attachment drop** — the gateway converts oversized output to a file attachment, and the media path policy can silently drop it (`last_delivery_error: 'N media attachment(s) dropped by media path policy'`) while the run itself shows ok. For long outputs prefer role-level file delivery (the role writes an MD and sends it itself) over relying on cron stdout delivery.
- **Using `origin` instead of explicit target** – `origin` sends back to the chat where the cron was triggered, not necessarily the desired group/topic. Always specify the full `telegram:<chat_id>:<topic_id>`.
- **Missing `.md` extension in MEDIA path** – The `hermes send` command expects a valid path; ensure the report file exists and ends with `.md`.
- **Incorrect script path in cron** – If using a wrapper script, ensure the `script:` field points to the correct wrapper (e.g., `wrappers/wrapper_superguard.sh`).
- **Language drift** – If the model changes or the prompt is overridden, the output may switch languages. Always enforce Russian in the prompt.
- **Permission denied on wrapper** – Forgetting `chmod +x` leads to “Permission denied” errors; fix by making the script executable.

## References
- See `references/telegram-targets.md` for examples of chat/topic IDs used in this deployment.
- See `templates/wrapper_template.sh` for a starter wrapper script.

## Related Skills
- `hermes-agent` – for general Hermes configuration (bundled, protected).
- `living-code-protocol` – for the full Living Code Protocol workflow (if exists).