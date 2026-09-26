# Hermes Send Command Reference

## Basic Usage
```bash
# Send to Telegram chat
hermes send --to telegram:-1001234567890 "Hello world"

# Send to Telegram topic
hermes send --to telegram:-1001234567890:252 "Hello topic 252"

# Send with media attachment
hermes send --to telegram:-1001234567890:252 "Check this chart: MEDIA:/tmp/chart.png"

# Send from file
hermes send --to telegram:-1001234567890:252 --file /tmp/report.md

# Send with subject
hermes send --to telegram:-1001234567890:252 --subject "[BOT UPDATE]" "Cycle 5 complete"
```

## Options
- `-t, --to TARGET`: Delivery target (required unless using stdin with platform default)
- `-f, --file PATH`: Read message body from file
- `-s, --subject LINE`: Prepend subject line
- `-l, --list`: List available targets
- `-q, --quiet`: Suppress stdout
- `--json`: Output raw JSON

## Target Formats
- `telegram` - uses home channel from config
- `telegram:-1001234567890` - specific chat
- `telegram:-1001234567890:252` - specific topic in chat
- `telegram:#mygroup` - channel by name (if resolved)

## Notes
- No LLM or agent loop needed for bot-token platforms
- Reuses gateway credentials from ~/.hermes/.env and config.yaml
- Message text is sent as-is; use MARKDOWNV2 formatting if needed
- For media: use `MEDIA:/absolute/path/to/file` in message text
- Escape special characters if they cause shell issues