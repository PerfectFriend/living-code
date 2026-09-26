# Cathedral-бот доставка APK в группу — повторяемый рецепт (2026-08-26)

## Контекст
Hermes сам не знает Telegram API natively; существуют ДВА бота на хосте:

- **@AskSteward_bot** — config.yaml `telegram.bot_token` (id 8885061690).
  **НЕ в группе**, и `getChat` для ней падает «chat not found». Не использовать
  для доставки APK.
- **@CathedralMaster_bot** (Cathedral) — токен в `~/.hermes/.env` под ключом
  `TELEGRAM_BOT_TOKEN` (id 8883516682). Состоит в **New Saint Crypto
  Inquizition** (`-1004431090317`), тема 23616.

## Команда (замерено curl'ом, работает)

```bash
TOKEN=$(grep '^TELEGRAM_BOT_TOKEN=' ~/.hermes/.env | cut -d= -f2)
curl -s -X POST "https://api.telegram.org/bot$TOKEN/sendDocument" \
  -F "chat_id=-1004431090317" \
  -F "message_thread_id=23616" \
  -F "document=@/absolute/path.apk" \
  -F "caption=📦 <капшинбилд>"
```

## Правила которые сломались бы если забудешь

- Бот из config.yaml bot_token — НЕ проектный. К нему не приклеиваться.
- Тема 23616 — это отдельный thread_id форума; без message_thread_id APK попадёт
  в General, что пророк не хочет.
- Если сессия видит bot_token в каком-то `.yaml` и начинает им ходить — стоп:
  сначала посмотри в `.env`, там prod-токен.

Связано: PXStoreExchange (accept-приём) и ApkExport ( /home/thomas/ApkExport) —
скрипты приёмки сначала записывают файл в ApkExport, потом выкладывают сюда,
потом пишут строку в LEDGER.md.