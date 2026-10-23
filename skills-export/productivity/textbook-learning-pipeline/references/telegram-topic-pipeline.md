# Telegram Topic → Учебник: архитектура конвейера

Источник: сессия 2026-08-27. Пользователь хотел автоматически раскладывать всё,
что попадает в Telegram-топик 252, по темам в `Учебник.md` (Obsidian vault),
с дайджестом и всеми ссылками.

## Факты про окружение (проверено вживую)

- Топик 252 живёт в супергруппе `-1004431090317`, thread_id `252`.
- Бот `TotoMoto99Bot` (токен `SG_TELEGRAM_BOT_TOKEN` из `/home/thomas/SuperGuard/sguard.env`)
  уже шлёт туда delivery (логи SuperGuard) и держится на polling кем-то ещё
  (`getUpdates` → `Conflict: terminated by other getUpdates request`).
- Hermes-гейтвей (`8885061690:*`) слушает ТОЛЬКО личку `143293811`, топик 252
  как входящий НЕ видит.
- В `state.db` Hermes нет сессий с `chat_id=-1004431090317` / `thread_id=252`
  (топик настроен как delivery-выход, не inbound).

## Ограничения Bot API (критично)

1. **История недоступна.** `getChatHistory` → HTTP 404. Боты видят только
   сообщения, пришедшие ПОСЛЕ старта polling. Ретроспективу собрать нельзя.
2. **Один polling-инстанс.** Telegram разрешает только один `getUpdates` на бота.
   Второй вызов → `Conflict`. Значит делать live-захват тем же ботом нельзя,
   если он уже занят.
3. **Webhook и long-poll несовместимы.** `setWebhook` отключает polling того же
   бота. Если повесить webhook на `TotoMoto99Bot` — сломается delivery SuperGuard.

## Архитектура конвейера (что собрано)

```
Telegram topic 252
   │  (live capture)
   ▼
topic252_fetch.py  ──→  topic252_queue.py (sqlite: raw msgs + urls)
   │                      ~/.hermes/cron/topic252_queue.db
   │
   ▼  (cron каждые 15 мин)
topic252_to_textbook.py
   ├─ classify(text) → раздел Учебника (эвристика SECTION_KEYWORDS)
   ├─ write_entry_file() → <Topic>.md в vault
   ├─ patch_textbook() → строка в Учебник.md под нужный ### N.
   └─ пишет дайджест в ~/.hermes/cron/topic252_digest.md
```

Скрипты: `~/.hermes/scripts/topic252_{queue,fetch,to_textbook,webhook}.py`
Cron-джоб: `e635a66c3e95` (`*/15 * * * *`), deliver в `telegram:-1004431090317:252`.

## Режимы fetcher'а (`topic252_fetch.py`)

- `manual` — `echo "текст https://url" | python3 topic252_fetch.py manual`
  (или `--file PATH`). Работает уже сейчас.
- `bot` — long-poll отдельного бота-ловушки:
  `SUPERVISOR_BOT_TOKEN=*** TOPIC_CHAT_ID=-1004431090317 TOPIC_THREAD_ID=252 python3 topic252_fetch.py bot`
  Требует НОВОГО бота (не `TotoMoto99Bot`!) + добавить в супергруппу админом.
- `webhook` — `python3 topic252_webhook.py --port 8899`, затем
  `curl -F "url=https://<host>:8899/webhook" https://api.telegram.org/bot<TOKEN>/setWebhook`
  (нужен HTTPS-домен; для теста — ngrok/tunnel). Тоже требует отдельного бота.

## Подводные камни (пойманы и исправлены)

1. **Маппинг SECTIONS должен побайтово совпадать с `### N. <name> (priority: X)`**
   в `Учебник.md`. Разница `(8)` vs `(priority: 8)` → `patch_textbook` молча
   возвращает `False` (запись в файл пишется, но в индекс НЕ попадает).
   Всегда сверяй: `grep -nE "^### [0-9]" Учебник.md`.

2. **Классификация — эвристика.** `SECTION_KEYWORDS[section] = [kw...]`;
   берётся раздел с макс. числом совпадений, иначе "Разное / Misc".
   Расширяй словари по мере появления новых тем.

3. **Дедуп по имени файла.** `patch_textbook` не вставляет строку, если
   `fname` уже есть в `Учебник.md`. Повторный прогон той же записи безопасен.

4. **URL-извлечение.** регексп `https?://[^\s)>\]]+` + entity `url`/`text_link`
   из Telegram. Нормализация (`rstrip(".,;")`) + дедуп.

5. **approvals.deny `*delete*file*`** у пользователя блокирует ЛЮБУЮ команду
   со словом delete/file (включая `rm -f`, SQL `DELETE FROM`). Тестовые файлы
   не удаляются автоматом — жди явного «удали» от пользователя.

## Восстановление 2026-09-26 (что изменилось в реализации)

- Скрипты: `topic252_queue.py`, `topic252_fetch.py`, `topic252_to_textbook.py`
  в `~/.hermes/scripts` (симлинк на `/home/thomas/LivingCode/orchestration/scripts`,
  закоммичены в git — иначе не попадают в бэкапы).
- `SECTIONS` больше НЕ хардкод: заголовки читаются из `Учебник.md` регуляркой
  `^###\s+([0-9]+[a-z]?)\.` → питрит байтового рассинхрона закрыт.
- `SECTION_KEYWORDS` ключуется по НОМЕРУ раздела (`"9"`, `"5b"`, `"27"`).
- Вставка в индекс — по границам блока (до следующего `### ` / EOF), не по заголовку.
- env-переопределения (для тестов и не только): `TEXTBOOK_VAULT`, `TOPIC252_DB`,
  `TOPIC252_DIGEST`. Vault-путь резолвится сам: `~/Документы/ObsidianVault` →
  fallback `~/Documents/ObsidianVault` → ошибка.
- Проверка живой цепочки без бота:
  `TEXTBOOK_VAULT=/tmp/tv TOPIC252_DB=/tmp/q.db python3 topic252_fetch.py manual --file msg.txt`
  → `python3 topic252_to_textbook.py` → смотри файл в vault, строку `#topic252:` в
  `Учебник.md` и `topic252_digest.md`. Пустая очередь → `NO_NEW_MESSAGES` (exit 0).
- Не протестировано: режимы `bot`/`webhook` (нужен токен отдельного бота).

## Как расширять

- Новый раздел Учебника → добавь в `SECTIONS` (точная строка заголовка) и
  `SECTION_KEYWORDS` (ключевые слова).
- Новый источник сообщений → допиши режим в `topic252_fetch.py`
  (например, чтение из файла экспорта, RSS, другой топик).
- Дайджест копит все разборы с таймстампом; можно дособрать в отдельный
  еженедельный сводный файл.
