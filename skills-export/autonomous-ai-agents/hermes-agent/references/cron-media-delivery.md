# Cron-job report delivery as media files

Configure a Hermes cron job so its report is sent as a **document attachment** (`MEDIA:`) to a Telegram topic/chat instead of plain text.

## When to use

Any prompt-based cron role (artist, musician, supervisor, inquisitor, producer) whose report is a Markdown file on disk and should land in a Telegram topic as a file, not as message text.

## Steps

1. **Write `MEDIA:<absolute-path-to-report.md>` as the last line of the agent prompt output.** The scheduler scans prompt output for this marker; when found it calls `send_document` with that file path.
2. **Set delivery on the cron job:**

   ```bash
   hermes cron edit <job-id> \
     --deliver telegram:<chat-id>:<topic-id> \
     --failure-deliver telegram:<chat-id>:<topic-id>
   ```

   `--deliver` is for successful runs; `--failure-deliver` for runs that errored. Both should point to the same topic.
3. **Verify the job record:** re-read `~/.hermes/cron/jobs.json` for that job id and confirm `deliver` and `failure-deliver` contain the Telegram target.
4. **Verify the prompt ends with the marker:** read the job's `prompt` field and confirm its final line is `MEDIA:<path>`.

## Pitfalls

- **Do not put the report text inline in the prompt.** The scheduler only sends text when there is no `MEDIA:` marker; a long inline report clutters the chat. Always write the report to a `.md` file first and emit the `MEDIA:` line.
- **The path must be absolute.** Relative paths break when the scheduler's working directory differs from yours.
- **`MEDIA:` must be the last line.** Anything after it is ignored or treated as part of the path.
- **One `MEDIA:` per run.** If the prompt emits multiple `MEDIA:` lines, only the last is reliably picked up.

## Related

- `references/cron-model-pinning.md` — changing model/provider of existing cron jobs.
- `references/background-systems.md` — delegation, cron, curator, kanban.
- `references/configuration.md` — config.yaml sections, toolsets.
