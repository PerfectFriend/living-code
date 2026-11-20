# Интеграция llama-tts (Qwen3-TTS) в w420_tts сервер

w420_tts (FastAPI, порт из `~/.w420/tts.json`, по умолчанию 8420) умеет работать движком `qwen3-tts-llamacpp` — каждый `/speak` шлёт `llama-tts` подпроцессом.

## Выбор движка

`W420_TTS_ENGINE=auto|qwen|xtts|fake` (env при старте сервера):

- `auto` (дефолт): qwen, если на месте бинарь + обе модели, иначе xtts.
- `qwen`: обязателен бинарь и модели, иначе `/health` → `error`.
- `xtts`: прежний CPU-путь (RAM-гейт ~6 ГБ MemAvailable, см. `xtts-v2-rocm-fix`).

Пути (env, дефолты):

```bash
W420_QWEN_TTS_BIN=~/.hermes/tools/llamacpp-vulkan-11671-linux-x64/llama-tts
W420_QWEN_TALKER=~/.w420/tts-models/qwen3-tts-1.7b-base-q8_0.gguf
W420_QWEN_MMPROJ=~/.w420/tts-models/mmproj-qwen3-tts-1.7b-q8_0.gguf
W420_HOME=~/.w420          # где искать tts-models по умолчанию
```

## Токен и запуск

Токен — НЕ в env процесса навсегда, а в `~/.w420/tts.env` (`W420_TTS_TOKEN=..., chmod 600`); приложение читает его оттуда, серверу можно передать тем же env при старте:

```bash
cd ~/.w420/tts-server   # копия пакета w420_tts из репозитория
W420_TTS_ENGINE=qwen W420_TTS_TOKEN=$(grep '^W420_TTS_TOKEN=' ~/.w420/tts.env | cut -d= -f2-) \
  W420_HOME=~/.w420 /home/thomas/.venv-tts11/bin/python -m w420_tts --port 8420
```

## Эндпоинты (заголовок `X-W420-Token` обязателен, кроме /health)

- `GET /health` → `{status, engine, device, msg, voices}`; `ready` + `engine=qwen3-tts-llamacpp, device=gpu-vulkan` = GPU-путь жив.
- `GET /voices`, `POST /voices` (wav body, заголовки `x-consent: 1`, `x-voice-name`), `DELETE /voices/{id}` — профили клонов; эталон: `~/.hermes/voice-memos/MasterVoice/master_voice.wav`.
- `POST /speak` `{text, lang: ru|en|es, voice_id, speed}` → `audio/wav` (кешируется по sha1 текста).

## Питфолы интеграции

- **Порт слушается только ПОСЛЕ загрузки движка**: uvicorn биндит сокет после lifespan — во время загрузки модели `connection refused` нормален, не пытайся переподнимать сервер.
- В подпроцессе llama-tts используй `--log-disable` (в этом билде `--silent` → `invalid argument`); `-ngl 99` обязателен, иначе уйдёт на CPU.
- голоса-источники для `-mm` не подходят: вокодер — только `mmproj-*.gguf` из `ggml-org` (см. `references/model-sources.md`).
- Если w420_tts недоступен, приложение (voice.rs `voice_say`) само фолбэкается на `espeak-ng` — TTS «из коробки» не ломается никогда.
- Общий venv с `qwen-tts` конфликтует по transformers: для XTTS нужен пин `transformers==4.40.2`; qwen-tts в отдельном venv.
