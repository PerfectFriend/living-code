---
name: llamacpp-tts-amd
description: "Use for local TTS voice cloning on AMD iGPU via llama.cpp."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [llamacpp, tts, qwen3-tts, gguf, vulkan, amd, voice-cloning]
    related_skills: [mlops/xtts-v2-rocm-fix, mlops/qwen3-tts-directml]
---

# Local TTS через llama.cpp (GGUF) на AMD iGPU — Linux

## When to Use

- Нужен локальный TTS с клонированием голоса на этой Linux-машине (Radeon 780M, gfx1103), когда ROCm/torch GPU недоступен и нужен именно GPU-путь.
- Когда озвучка в приложении (w420_tts / голосовой pipeline) должна идти через llama-tts вместо XTTS-CPU.

ROCm-сборка torch чип gfx1103 не поддерживает, поэтому GPU-путь для TTS на этой машине — **только llama.cpp** (ggml HIP/Vulkan видит Radeon 780M, ~7.9 ГБ VRAM). Проверенный стек: `llama-tts` из Vulkan-сборки + Qwen3-TTS GGUF (talker + mmproj-вокодер).

## Стенд

- Бинарь: `~/.hermes/tools/llamacpp-vulkan-11671-linux-x64/llama-tts` (рядом `libggml-vulkan.so`); `-ngl 99` уносит все слои на GPU.
- Модели лежат в `~/.w420/tts-models/` — источники и размеры см. `references/model-sources.md`.

## Команда (проверено end-to-end)

```bash
B=~/.hermes/tools/llamacpp-vulkan-11671-linux-x64
$B/llama-tts -m ~/.w420/tts-models/qwen3-tts-1.7b-base-q8_0.gguf \
  -mm ~/.w420/tts-models/mmproj-qwen3-tts-1.7b-q8_0.gguf \
  -p "Текст для озвучки" --tts-lang ru \
  --tts-speaker-file /path/to/ref.wav \
  -o out.wav -ngl 99
```

## Правила и питфолы

- Вокодер подаётся через **`-mm` (mmproj)**, а не `-mv`: в `llama-tts` флаг `-mv` отклоняется (`error: invalid argument: -mv`) — он есть только у `llama-server` (OuteTTS-путь).
- Без `-mm` — `no mmproj provided, use --mmproj`; не тот вокодер — `mtmd_init_from_file: Failed to load CLIP model`.
- GGUF обязан быть llama.cpp-нативным (репы `ggml-org`). Репы с ONNX-кодеком + predictor (напр. RU-stress вариация) **не запускаются** в llama-tts: `missing a required special token in vocab` — это под transformers-пайплайн, не под llama.cpp.
- Клонирование голоса — через `--tts-speaker-file` (wav/mp3, 3–30 с). Эталонный голос владельца: `~/.hermes/voice-memos/MasterVoice/master_voice.wav` (~27 с).
- Язык — ISO 639-1: `--tts-lang ru` (не `russian`).
- **VRAM:** пик ~2.3 ГБ (talker 1.85 ГБ q8_0 + вокодер 0.45 ГБ) из 8 ГБ — влезает с запасом. Замер вживую: `/sys/class/drm/card1/device/mem_info_vram_used` (после выгрузки ~0.7 ГБ).
- **Скорость на 780M:** ~1.2–1.3x realtime (112 аудио-кадров за ~7 с генерации + вокодер).
- Вывод — WAV 24 кГц; для Telegram: `ffmpeg -i in.wav -c:a libopus out.ogg`.
- CPU-режим XTTS на этой машине см. в `xtts-v2-rocm-fix` (там же питфол по OOM при заполненном cgroup).
- При вызове `llama-tts` из подпроцесса (w420_tts и т.п.) для тишины используй `--log-disable` — флага `--silent` в этом билде нет (`invalid argument`).
- **Base GGUF без stress-LoRA НЕ годится для русского**: модель неверно расставляет ударения, и клонированный голос звучит «детским/комическим». Для русского нужны веса `sknyazev/qwen3-tts-12hz-1.7b-ru-stress-gguf` (LoRA v3, stress через U+0301 после гласной). Production-стек, который это уже делает сам (автоударения + клон + Vulkan + serve :8080): **voicy** — см. скилл `voice-processing` → `references/local-russian-tts-engines.md`.

## Интеграция в w420_tts сервер

Рецепт (env движка, токен в `~/.w420/tts.env`, эндпоинты, питфол «порт слушается только после загрузки модели»): `references/w420-tts-server-integration.md`.

## Боты в Telegram

Стоящее правило: боты отвечают голосом (ogg через этот TTS, фолбэк espeak-ng), длинный текст — частями, содержимое голосовых пользователей не логировать. Шаблон инструкции для ботов: `~/ИНСТРУКЦИЯ-TTS-ДЛЯ-БОТОВ.md`.
