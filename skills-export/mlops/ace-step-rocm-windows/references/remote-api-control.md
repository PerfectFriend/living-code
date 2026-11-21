# Удалённое управление ACE-Step API (Windows-хост в Tailscale, напр. totomoto)

## Запуск сервера — только на самом хосте
PowerShell от администратора на Windows-ноуте: открыть firewall на 8001 и поднять
`python -m acestep.api_server --host 0.0.0.0 --port 8001`
(готовый скрипт: `RadioArmageddonFM/scripts/start-acestep-totomoto.ps1`).
С Linux-хоста проверка: `GET http://<tailscale-ip>:8001/health` (имя хоста — если резолвится magic DNS).
Если `/health` не отвечает — сервер выключен; не выдумывай результат, зафиксируй в отчёте и переходи на фолбэк.

## Генерация: POST /release_task
JSON body:
- `prompt` = caption — «теги стиля» через запятую на английском: жанр, инструменты, настроение,
  вокальный стиль, темп вида `124 bpm`; макс ~512 символов.
- `lyrics` = текст со структурными тегами `[Intro]/[Verse]/[Chorus]/[Bridge]/[Outro]` и вокальными
  тегами внутри них (напр. `[Chorus - raspy shouting vocal]`); чистая музыка — `lyrics: "[Instrumental]"`.
- `vocal_language` (для русского `"ru"`), `bpm`, `key_scale`, `time_signature`, `audio_duration` (сек),
  `seed` / `use_random_seed`, `inference_steps: 8` (turbo), `audio_format`, `batch_size`, `thinking`, `use_format`.
Ответ `{"data":{"task_id": ...}}` → опрашивать `POST /query_result {"task_ids": [...]}` до статуса готовности,
затем забрать файл (путь из результата или `GET /v1/audio`). Асинхронный вариант:
`POST /v1/music/generate` → poll `GET /v1/jobs/{job_id}`.

## Правила
- Один запрос за раз: очередь in-memory, uvicorn workers=1, одна GPU — параллельные вызовы встают в очередь.
- Готовые пресеты caption/lyrics по эмоциям (angry/cheerful/calm/hype) — `RadioArmageddonFM/ace_jingle.py` (словарь EMO);
  рабочая HTTP-обёртка — `RadioArmageddonFM/radio_gen.py` (`_ace_step_generate_once`, ACE_STEP_URL = Tailscale-IP:8001).
