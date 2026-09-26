# Telegram Topic Delivery Pattern for Living Code

This document documents the pattern used to send reports and messages to a specific Telegram topic in the Living Code system.

## Target Format
- Group chat ID: `-1004431090317`
- Topic ID for reports: `252`
- Full target: `telegram:-1004431090317:252`
- Personal chat for voice: `telegram:143293811:531529`

## Usage in Cron Wrappers
All agent wrapper scripts (`wrapper_*.sh`) in `/home/thomas/.hermes/scripts/wrappers/` use this pattern:

```bash
TARGET="telegram:-1004431090317:252"
REPORT="/home/thomas/LivingCode/reports/$(basename $0)-$(date +%Y%m%d-%H%M).md"
hermes send --to "$TARGET" "MEDIA:$REPORT"
```

## Voice Communication
Voice messages are sent only to the personal chat:
```bash
hermes send --to telegram:143293811:531529 "MEDIA:/path/to/voice.ogg"
```

## Language Requirement
All reports sent to the group topic must be in Russian only. No English allowed in reports.

## Error Handling
Common error: `delivery error: Telegram send failed: Timed out`
- Usually resolves on retry
- Verify target with `hermes send --list telegram`

## Related Skills
- `telegram-bot-api-usage` - for direct Bot API usage
- `hermes-gateway-setup` - for gateway configuration
- Individual agent wrappers in `/home/thomas/.hermes/scripts/wrappers/`