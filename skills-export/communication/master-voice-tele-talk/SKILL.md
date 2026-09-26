---
name: master-voice-tele-talk
description: Use when user sends voice via Telegram with MasterVoice.
---

# MasterVoiceTeleTalk

Отправка голосовых сообщений пророку (Торквемада) ЕГО ЖЕ клонированным голосом через Telegram-бота.

## Что это

Пайплайн: текст -> XTTS v2 (клонирование голоса MasterVoice) -> OGG -> Telegram Bot API `sendVoice` в топик 252 группы отчётов.

Голос пророка сохранён один раз и переиспользуется:

- **Reference-файл:** `/home/thomas/.hermes/voice-memos/MasterVoice/master_voice.ogg`
  (оригинал пойман Hermes-ботом 2026-08-28 03:06, 7.46с, opus 48kHz mono)
- НЕ путать с `/home/thomas/.hermes/voice-memos/hello_voice.ogg` (старый, НЕ пророк)
- НЕ путать с `/home/thomas/voice2_*.mp3` (это синтезы агента, не пророк)

## Инструменты пайплайна

- **Синтез:** `/home/thomas/scripts/telegram_voice_clone.sh`
- **XTTS venv:** `/home/thomas/.venv-tts11/bin/python` (TTS 0.22.0, CPU, python3.11)
- **Токен бота:** `TELEGRAM_BOT_TOKEN` в `/home/thomas/.hermes/.env` (НЕ раскрывать, читать через grep, длина только)
- **Цель:** chat_id `-1004431090317`, thread `252` (стандартный гейтвей отчётов)

## Контракт скрипта (реальный, из исходника)

```
bash /home/thomas/scripts/telegram_voice_clone.sh <input_ogg> <text> <language> <output_ogg>
```

- `$1` input_ogg — reference-голос (для MasterVoice = MasterVoice/master_voice.ogg)
- `$2` text — что сказать
- `$3` language — `ru`
- `$4` output_ogg — куда сохранить результат

Скрипт сам: конвертит OGG→WAV 22050Hz mono (ffmpeg), гонит XTTS v2, конвертит обратно в OGG/Opus 64k.

## Шаги (каждый раз одинаковые)

### 1. Синтез нужного текста твоим голосом

```bash
cd /home/thomas/scripts
bash telegram_voice_clone.sh \
  /home/thomas/.hermes/voice-memos/MasterVoice/master_voice.ogg \
  "ТЕКСТ_СООБЩЕНИЯ" \
  ru \
  /tmp/master_voice_out.ogg
```

Проверить, что `/tmp/master_voice_out.ogg` создался (`ls -la`, должен быть ~100KB OGG).

### 2. Отправка в Telegram (через Bot API, токен из .env)

`hermes send --voice` НЕ поддерживает войс — шлём напрямую через curl + Bot API:

```bash
TOKEN=$(grep -oE '^TELEGRAM_BOT_TOKEN=.+' /home/thomas/.hermes/.env | cut -d= -f2-)
curl -s -F "chat_id=-1004431090317" \
     -F "message_thread_id=252" \
     -F "voice=@/tmp/master_voice_out.ogg" \
     -F "caption=ПОДПИСЬ" \
     "https://api.telegram.org/bot$TOKEN/sendVoice"
```

Жду в ответе `{"ok":true,"result":{"message_id":...}}` — это значит ушло.

## Типовые сценарии

### Голосовой отчёт (например, по долгам SuperGuard)
Текст = краткий отчёт (что сделано, реальный результат). Подпись: `Отчёт Машины Кода, голосом пророка`.

### Мудрость
Текст = короткая мудрость в духе пророка (курилка, «не верь не бойся не проси», еретики). Подпись: `Мудрость, голосом пророка`.

### Анекдот
Текст = короткий анекдот про инквизитора/еретика/курилку. Подпись: `Анекдот, голосом пророка`.

## Питфоллы (реальные, проверенные)

1. **Не путать reference-голос.** `hello_voice.ogg` и `voice2_*.mp3` — НЕ пророк. Только `MasterVoice/master_voice.ogg`.
2. **XTTS v2 на ROCm/AMD GPU сломан** (HIP error в F.pad) — скрипт гонит CPU (venv-tts11). Так и должно быть, не чинить на GPU.
3. **`hermes send` не умеет `--voice`** — только текст/файл. Войс шлём строго через curl + Bot API.
4. **Токен не раскрывать** — только длина через `echo ${#TOKEN}`. Читаем из `.env` на лету.
5. **Reference должен быть ≥6с** — `master_voice.ogg` 7.46с, ок.
6. **Синтез ~30с на CPU** (real-time factor ~1.6) — не торопить, ждать `Done:` в выводе.

## Верификация (честно, без фейка)

- `ls -la /tmp/master_voice_out.ogg` — файл есть и ~100KB
- `curl ... sendVoice` вернул `{"ok":true}` — ушло в топик 252
- Если `{"ok":false}` — проверить токен/thread, не врать про «отправлено»

## Память

Правильный reference закреплён в MEMORY.md (MasterVoice). При смене голоса — обновить и тут, и в памяти.