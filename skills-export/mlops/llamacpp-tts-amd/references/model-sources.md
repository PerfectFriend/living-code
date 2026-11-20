# Источники GGUF-моделей Qwen3-TTS для llama.cpp (llama-tts)

Рабочая пара — из репов `ggml-org` (llama.cpp-нативный формат, вокодер = отдельный `mmproj-*.gguf`):

| Файл | Репозиторий HF | Размер | Назначение |
|---|---|---|---|
| `Qwen3-TTS-12Hz-1.7B-Base-Q8_0.gguf` | `ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF` | ~1.85 ГБ | talker (основная модель), `-m` |
| `mmproj-Qwen3-TTS-12Hz-1.7B-Base-Q8_0.gguf` | тот же | ~0.45 ГБ | вокодер/токенизатор 12 Гц, `-mm` |
| `Qwen3-TTS-12Hz-1.7B-Base-Q4_K_M.gguf` + `mmproj-...-Q4_K_M` | тот же | ~1.0 ГБ | облегчённый вариант, если VRAM впритык |

Скачивание:
```bash
curl -sL -o ~/.w420/tts-models/qwen3-tts-1.7b-base-q8_0.gguf \
  "https://huggingface.co/ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF/resolve/main/Qwen3-TTS-12Hz-1.7B-Base-Q8_0.gguf"
curl -sL -o ~/.w420/tts-models/mmproj-qwen3-tts-1.7b-q8_0.gguf \
  "https://huggingface.co/ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF/resolve/main/mmproj-Qwen3-TTS-12Hz-1.7B-Base-Q8_0.gguf"
```

## Что НЕ качать под llama-tts

- Репы вида `sknyazev/qwen3-tts-12hz-1.7b-ru-stress-gguf` (talker + predictor GGUF + ONNX-кодек) — гибридный transformers/ONNX пайплайн; в `llama-tts` падает `missing a required special token in vocab`.
- `Serveurperso/Qwen3-TTS-GGUF` (0.6b/1.7b `qwen-talker-*` + `qwen-tokenizer-12hz-*`) — вокодер оттуда как `-mm` даёт `Failed to load CLIP model`. Предпочитай `ggml-org`.

## Референсные голоса

- Эталон владельца: `~/.hermes/voice-memos/MasterVoice/master_voice.wav` (~27 с; llama-tts читает wav/mp3).
- Минимум для клона: 3 с, комфортно 20–30 с, не тише RMS 0.003.
