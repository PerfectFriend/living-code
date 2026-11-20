---
name: radio-jingle
description: Use when making radio jingles or emotional TTS voice.
---

# Radio Armageddon — джинглы и голос (рабочий пайплайн v2)

Репозиторий: `~/RadioArmageddonFM` (ветка main). Ключевые файлы: `vd_voice.py`, `jingle_build.py`, `radio_gen.py`, `characters.py`, `stream_queue.py`. Коммит v2: `d9b6306`.

## 1. TTS-сервер voicy (клон голоса + автоударения RU)

- Бинарь: `~/build/cache/cargo-target/release/voicy` (собран из `~/voicy/rust`).
- Native libs + модели: `voicy setup --yes` → `~/.cache/voicy/lib/linux-x64-vulkan`, модели в `~/.cache/voicy/models` (там `qwen3-tts-12hz-1.7b-ru-stress-gguf` q5_k на Vulkan).
- Python-fallback (только если native нет): `~/voicy/.venv` (torch 2.15 CPU, qwen-tts, faster-whisper, av>=19, soundfile, transformers 4.57.6).
- Запуск: `cd ~/voicy && ~/build/cache/cargo-target/release/voicy serve --port 8080 --url http://127.0.0.1:8080`
- **Gotcha:** отдельный долгоживущий `serve` между сессиями падает (exit 137) — поднимай сервер **внутри одного background-задания** вместе с генерацией и гаси в конце.
- Голос Мастера: `./voicy add-voice ~/.hermes/voice-memos/MasterVoice/master_voice.wav master` (референс 27.4 с длиннее оптимума 8–14 с — можно нарезать лучший кусок). Синтез: `./voicy say --voice master --speed 1.0 --format wav "текст" out.wav`.

## 2. Эмоции — ТОЛЬКО через instruct (документация Qwen3-TTS)

- ru-stress GGUF в voicy **не имеет канала instruct**; `speed≠1.0` у модели роняет разборчивость (CER до 25%, ADR voicy 0005) — всегда `--speed 1.0`, темп делай пост-fx.
- voicy ADR 0012: запятая внутри фразы = пауза/разрыв; режь текст на короткие реплики-«вдохи». Одним длинным куском модель обрезает на полуслове — только покусочно.
- Эмоции: PyTorch-модель `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` (уже в HF-кэше), скрипт `vd_voice.py`: `~/voicy/.venv/bin/python vd_voice.py <angry|cheerful|calm|hype> /tmp/vd_voice` → `generate_voice_design(text=line, instruct=<русский тембр+эмоция>, language="Russian")`. **bf16 обязателен — float32 OOM-killed (exit 137)**. Скорость ~35 с на 3 реплики на CPU.

## 3. Сборка джингла (ТЗ пользователя)

`jingle_build.py <emotion> <voice.wav> <out.mp3>`:
- bed от ACE-Step (эндпоинт — `ACE_STEP_URL` в `radio_gen.py`, env override; IP не хардкодить), модель acestep-v15-turbo, длиной **T = 2 × длительность голоса**, свой жанр/BPM на эмоцию, промпт со словами loud/punchy/full mix;
- SFX ДО текста (райзер, 1 бар) и ПОСЛЕ (импакт, последний бар) — на BPM-сетке (bar = 60/bpm*4), синтез **numpy** в самом скрипте;
- голос вступает через 1 бар; ducking музыки под голосом мягкий (sidechaincompress ratio=3 ≈ −4 дБ); финал loudnorm I=-14 TP=-1.5.

**ffmpeg gotchas (все реально ловились):** метка `[v]` в filter_complex — `v` это stream specifier, падает «matches no streams» → метки только `[vox]/[bedd]/[intr]/[outr]/[aout]`; `adelay=0|0` невалиден → `anull`; `amix duration=first` обрезает по первому входу → самая длинная ветка (bed) первой; всем веткам нужен `aresample=44100`; в `sine`/`lowpass`/`bandpass` нельзя `t` в выражениях → SFX только numpy/soundfile.

## 4. Доставка в Telegram (топик 252, chat -1004431090317)

- `~/Projects/TGSend/tg_send_file.py <file.ogg> "caption" -1004431090317 252` (venv `~/.hermes/installs/tg-mtproto`), по умолчанию voice note.
- **Gotcha:** slow-mode в топике огромный (видели 892 с); параллельные процессы → `database is locked` на сессии Telethon; дисконнект при долгом ожидании. Шли **строго последовательно, одним процессом**, скрипт сам ждёт slow mode. Перед повтором делай `pkill -f tg_send_file.py`.

## 5. Проверки

- Длительности: `ffprobe -show_entries format=duration`; цель: total ≈ 2 × voice.
- Обрезание речи ловить ASR: `POST http://127.0.0.1:8080/v1/audio/transcriptions` (multipart file) — все слова слогана должны быть в транскрипции (в `jingle_emotions.py` есть `asr_check_safe`).
- Голос в миксе не должен тонуть в беде: цель — mean_volume голосового сегмента в пределах ~3 дБ от интро (`volumedetect`); ниже — поднимай голос (loudnorm/gain), а не только ducking.
- Быстрый ASR-гейт на CPU: 16 кГц моно + модель `tiny` (большие faster-whisper на 22 с аудио не влезают в таймаут инструмента). В пакетных сборках отключай встроенную ASR-проверку (NO_VERIFY=1) — иначе длинный цикл убьют по бюджету посреди сборки.
- ACE-Step 1.5 умеет вокал прямо в генерации: `lyrics` + теги `[Intro]/[Chorus]...` + вокальные теги + `vocal_language=ru` + `thinking=true` + `use_format=true` — контракт в `radio-jingle-production` → `references/ace-step-1.5-api.md`, враппер `ace_jingle.py`.
