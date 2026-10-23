---
name: suno-playlist-downloader
description: "Use when downloading a public Suno playlist: setup, traps."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [suno, music, download, playlists, media, m4a]
---

# Suno playlist downloads (zarigata/sudodownloader)

Инструмент: https://github.com/zarigata/sudodownloader — качает любой ПУБЛИЧНЫЙ
плейлист Suno в m4a: без аккаунта, без лимитов, с resume. Локальная копия:
`~/Projects/sudodownloader` с готовым `.venv` (зависимости установлены).

## When to Use

- Пользователь просит скачать плейлист/альбом из Suno (ссылка вида
  `https://suno.com/playlist/<uuid>`).
- «Скачай мне мои треки из Suno», «сохрани плейлист в ~/Music».
- Настройка/починка sudodownloader после переустановки системы или обновления.

## Порядок

1. **Аудит перед первым запуском** (правило для малозвёздного стороннего кода):
   прочитать `suno_dl.py` и лаунчер целиком; проверить, что единственный сетевой
   контакт — `studio-api.prod.suno.com`, а subprocess — только ffmpeg; озвучить
   вердикт пользователю до запуска.
2. **Smoke-тест установки**: запуск с нулевым UUID
   (`https://suno.com/playlist/00000000-0000-0000-0000-000000000000`) должен дать
   корректную панель «Playlist not found…» и exit 1 — значит API-путь жив, не надо
   гнать настоящий плейлист наугад.
3. **Проба API перед скачиванием** — имя/автор/число треков + публичность:
   `curl -s -A "Mozilla/5.0" https://studio-api.prod.suno.com/api/playlist/<uuid>`
   (поля `name`, `by`, `tracks`). 404/ошибка → плейлист не публичный: в Suno
   playlist → ⋯ → Make Public.
4. **Запуск** — только через venv (см. Ловушки):
   `cd ~/Projects/sudodownloader && .venv/bin/python suno_dl.py "<url>" [--out DIR] [--mp3]`
5. **Проверка**: в итоговой таблице `N downloaded · 0 failed`, exit 0; выборочно
   `file` на клип — настоящий это `ISO Media, MP4 Base Media v1` ~2.5–4.5 МБ,
   а не заглушка.

## Поведение и CLI

- Вывод по умолчанию: `<cwd>/suno_downloads/<имя плейлиста>/`, имена
  `NN - Track.m4a` по порядку плейлиста.
- Resume: повторный запуск пропускает уже скачанное (по имени файла) — прерванный
  прогон просто перезапускается целиком.
- `--mp3` — транскод через системный ffmpeg (`/usr/bin/ffmpeg` есть).
- Повторяющиеся названия треков — РАЗНЫЕ клипы/версии одной песни в Suno:
  не сливать и не дедупить; нумерация `NN` различает их и держит порядок.
- `SUNODL_NO_PAUSE=1` убирает финальный «Press Enter» (лаунчер ставит сам;
  нужен для неинтерактивных запусков).

## Ловушки

- **Системный python uv-управляемый (PEP 668)** — зависимости ставить только в
  venv; детали и смежные ловушки в скилле `local-dev-toolchain`.
- **Стоковый `start-linux.sh` падает на первом запуске**: делает
  `pip install --user` в системный python → `externally-managed-environment`.
  Чинить локальную копию: приоритет существующего `.venv/bin/python`, при
  отсутствии — создать venv и поставить requirements в него;
  `--break-system-packages` / `--user` не предлагать.
- **Лаунчер делает `cd` в свой каталог перед exec**, поэтому без `--out` файлы
  падают в `~/Projects/sudodownloader/suno_downloads/<имя>/` независимо от того,
  откуда запущено. Пользовательские папки (например
  `~/Music/suno_downloads/<имя>/`) — только через явный `--out`.
