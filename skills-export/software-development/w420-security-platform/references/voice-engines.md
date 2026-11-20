# Voice engines (TTS/STT) for W420

Server: FastAPI on 127.0.0.1:8420, run as `<python из tts.json> -m w420_tts --port 8420` from `~/.w420/tts-server` (пакет `w420_tts` — копия `tts-server/w420_tts` из репо). All endpoints except `/health` require header `X-W420-Token` (token in `~/.w420/tts.env`, chmod 600, never in chat/logs/git). Config `~/.w420/tts.json` хранит `port`, `tts_engine` и **путь к python venv-а** (`python`: `/home/thomas/.venv-tts11/bin/python`).

## Engine selection
`~/.w420/tts.json` → `tts_engine`: **`xtts`** (XTTS-v2 + клонирование голоса — `/voices` с consent-заголовком, `/speak` по `voice_id`), `espeak` (мгновенный фолбэк). STT — faster-whisper на любом движке.

## Восстановление после чистки диска (~/.w420 стёрт)
Модель XTTS живёт в HF-кэше `~/.local/share/tts/tts_models--multilingual--multi-dataset--xtts_v2` (~1.8 ГБ) и обычно переживает чистку; теряется только runtime-каталог. Восстановление без перезакачки модели:
```bash
mkdir -p ~/.w420/tts-server && cp -r ~/TorquemadaAGI/tts-server/w420_tts ~/.w420/tts-server/
# ~/.w420/tts.json: {"dir": "/home/thomas/.w420/tts-server", "tts_engine": "xtts", "port": 8420, "python": "/home/thomas/.venv-tts11/bin/python"}
```

## XTTS-v2: venv-фикс (обязателен)
TTS 0.22.0 несовместим с `transformers` новее ~4.40: падает `ImportError: cannot import name 'BeamSearchScorer'`. В venv принудительно: `pip install "transformers==4.40.2"`. Побочка: в общем venv это ломает пакеты, требующие новее (например qwen-tts хочет 4.57) — для XTTS это неважно, но держите в уме при шаренном venv.

## XTTS-v2 на CPU: RAM-гейт — это cgroup, а не просто free RAM
Загрузка модели на CPU держит ~4.2 ГБ anon-rss. OOM-kill приходит от **memory cgroup user-slice**, а не от общей свободной памяти: проверяй BOTH — `MemAvailable` из `/proc/meminfo` (порог ~6 ГБ) И `memory.current` vs `memory.max` в `/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/` (если slice уже на лимите — любой процесс с 4 ГБ anon получит kill). Доказательство в `dmesg`/`journalctl -k`: «Memory cgroup out of memory: Killed process … anon-rss». Сервер теперь сам гейтит загрузку (RAM-гейт в `load_engine`) и отвечает `/health` со `status:"error"` и честным сообщением вместо молчаливого убийства. Чтобы XTTS поднялся «прямо сейчас» — освободить ~4 ГБ в slice (самый жирный потребитель обычно IDE/java).

## uvicorn + FastAPI lifespan: порт слушается ТОЛЬКО после загрузки модели
`uvicorn.run(app, …)` с lifespan-ом сначала выполняет startup (грузит модель), и только потом биндит сокет. Поэтому `connection refused` на 8420 во время загрузки — норма, а не падение: опрашивать `GET /health`, пока не станет `ready`, не перезапускать процесс.

## Фолбэк в приложении (обязателен)
`voice_say` в `voice.rs` при недоступности/ошибке XTTS-сервера синтезирует через `espeak-ng -v <lang> -s 150 -w <wav> <text>` и возвращает WAV — TTS работает всегда, даже когда нейросеть не поднялась. Не убирать этот фолбэк.

## Verification after ANY engine change
Restart the server, then with real curl:
- `GET /health` → `status:"ready"` and `engine` field must show the expected engine (во время загрузки статус `loading` — ждать).
- `POST /speak` with the token → HTTP 200 + WAV bytes (non-trivial size).
- Cloning: `POST /voices` (multipart WAV + consent) → `voice_id`, затем `/speak` с этим `voice_id`.
Never claim TTS works without both responses.

## Out-of-the-box rule
TTS/STT must work with zero extra setup: server startable with the one-liner above, default engine XTTS-v2 с фолбэком на espeak-ng на стороне приложения, and the Rust side must treat the voice server as optional (UI shows the server state, never blocks on it).
