# Telegram Bot Token Configuration Pattern

## Issue
Multiple places in the codebase use Telegram bot tokens:
1. Main Telegram bot (SuperGuardTelegramBot) - from `settings.telegram_bot_token`
2. ActuatorHealthMonitor notifier - from notifier config in database
3. DetectionEngine alarm notifications - uses `get_telegram_bot()` which creates SuperGuardTelegramBot

## Token Sources Priority
1. **Primary**: `settings.telegram_bot_token` from `.env` (TELEGRAM_BOT_TOKEN)
2. **Notifier**: `notifier.config.get('bot_token')` from database
3. **Fallback**: `SG_TELEGRAM_BOT_TOKEN` from `sguard.env`

## Required Environment Variables
```bash
# .env (FastAPI app)
TELEGRAM_BOT_TOKEN=8711875181:AAEXplOLwvsxMRV1iSR7i7f5Wygf-JK5Av8
TELEGRAM_CHAT_ID=143293811
TELEGRAM_ENABLED=true

# sguard.env (standalone config)
SG_TELEGRAM_BOT_TOKEN=8711875181:AAEXplOLwvsxMRV1iSR7i7f5Wygf-JK5Av8
SG_CHAT_ID=143293811
```

## Common Issues
1. **Placeholder tokens**: Database stores `8711875181:***` as placeholder - must be replaced with real token
2. **Multiple sources**: Different components read from different sources
3. **Bot initialization**: Bot must be properly started with `await bot.start()` and polling task running

## Verification Commands
```bash
# Check token in .env
grep TELEGRAM_BOT_TOKEN /home/thomas/SuperGuard/superguard-api/.env

# Check token in sguard.env
grep SG_TELEGRAM_BOT_TOKEN /home/thomas/SuperGuard/sguard.env

# Check notifier config in DB
sqlite3 /home/thomas/SuperGuard/superguard-api/superguard.db "SELECT config FROM notifiers"

# Test bot directly
python3 -c "
import asyncio
from telegram import Bot
async def test():
    bot = Bot(token='8711875181:AAEXplOLwvsxMRV1iSR7i7f5Wygf-JK5Av8')
    me = await bot.get_me()
    print(f'Bot: @{me.username}')
    await bot.send_message(chat_id=143293811, text='Test')
asyncio.run(test())
"
```