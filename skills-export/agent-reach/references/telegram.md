# Чтение Telegram-каналов и чатов через user API (Telethon)

Use when: нужен текст постов Telegram-канала/чата, а публичное превью `https://t.me/s/<channel>` не отдаёт посты (у малых каналов редиректит на страницу вступления — только шапка и счётчик подписчиков). Agent Reach Telegram не покрывает.

## Рецепт

1. Скрипты взять из `github.com/awrshift/skill-telegram` (raw): `scripts/tg_fetch_channels.py`, `scripts/tg_read.py`, `scripts/sanitizer.py` — fetch-скрипт импортирует `sanitizer` из своей директории, скачивать вместе.
2. Креды: `set -a; source ~/.hermes/secrets/tg_mtproto.env; set +a` (TG_API_ID / TG_API_HASH / TG_PHONE). Значения не печатать, не логировать, не коммитить.
3. Сессия: `export TG_SESSION=~/.hermes/secrets/nexx_mtproto.session` (или флаг `--session`). Одна сессия — один клиент: не запускайте два Telethon-процесса с одним файлом сессии параллельно.
4. Интерпретатор с telethon: `~/.hermes/installs/tg-mtproto/venv/bin/python` — путь именно `venv/bin/python`.
5. Чтение канала в JSONL: `python tg_fetch_channels.py --channel <username> --limit 100 --output out.jsonl` — одна строка JSON на сообщение (channel, id, date, text, links, views, forwards).
6. Проверка результата: посчитать записи в jsonl и вывести id + date + начало текста — отчитываться по реально полученным данным, а не «канал прочитан».

## Pitfalls

- `--pretty` выводит многострочный JSON, а не JSONL — для построчного парсинга (`json.loads` по строке) запускайте без него, либо `--output file.jsonl`.
- Не тратьте время на `t.me/s/<channel>` и web_search по имени канала: превью часто пустое, а поиск находит каталоги, а не посты. Сразу Telethon.
- User API = полный доступ аккаунта пользователя: только чтение, никаких постов/комментариев/реакций/рассылок от его лица.
- Файл сессии — личность пользователя: не копировать в репозитории, не попадать в логи/скриншоты.
- Сессия привязана к аккаунту: если канал приватный и аккаунт не вступил — `get_messages` вернёт пусто/ошибку, это норма, а не баг скрипта.
