# Установка русского голоса для Piper TTS

**Дата:** $(date +%Y-%m-%d_%H:%M:%S)

## Что сделано

1. **Скачан русский голос Piper**: `ru_RU-irina-medium.onnx`
   - Путь: `/home/thomas/.hermes/cache/piper-voices/ru_RU-irina-medium.onnx`
   - Размер: ~60 МБ
   - Файл конфигурации: `.json` присутствует

2. **Проверка доступности голоса**
   - Голос успешно загружается через `PiperVoice.load()`
   - Голос используется в обработчике `telegram_voice_changer_handler.py`

3. **Тестовый синтез**
   - Текст: "Привет, это тест русского голоса Piper TTS"
   - Выходной файл: `/tmp/piper_ru_test.wav`
   - Формат: WAV, 22050 Гц, моно, 16-bit
   - Длительность: ~1.5 секунды

## Как использовать

Голос доступен в обработчике голосовых сообщений:
- При получении голосового сообщения в Telegram бот распознает речь через Whisper (ru)
- Затем синтезирует ответ через Piper с выбранным голосом
- По умолчанию используется первый найденный русский голос (сейчас `ru_RU-irina-medium`)

## Доступные голоса Piper

- `ru_RU-irina-medium` (установлен)
- `en_US-lessac-medium` (запасной английский)

Для добавления дополнительных голосов используйте:
```bash
python -m piper.download_voices --download-dir /home/thomas/.hermes/cache/piper-voices <voice_name>
```

Где `<voice_name>` например: `ru_Yaroslava-medium`, `ru_Svetlana-medium` и т.д.

## Логи и мониторинг

- Обработчик запущен как фоновый процесс (PID: $(pgrep -f telegram_voice_changer_handler))
- Логи записываются в `/tmp/vc_handler.log`
- Для просмотра последних записей: `tail -f /tmp/vc_handler.log`

---
*Отчёт создан автоматически.*