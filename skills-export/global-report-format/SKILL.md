---
name: global-report-format
description: "Global report format."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [reporting, format, delivery, russian]
    related_skills: [monitor_llm_keys, cron, godmode-coder]
---
# Global Report Format

**Триггер**: Use when generating any system report, cron job output, or monitoring summary delivered via Telegram.

**Behavior**: All reports follow these global conventions:

1. **ТИКСОВЫЕ СООБЩЕНИЯ ЗАПРЕЩЕНЫ ПОЛНОСТЬЮ** — никогда не отправлять текст через `hermes send -t`, только `MEDIA:/path/to/report.md`

2. **ТОЛЬКО РУССКИЙ ЯЗЫК** — весь текст отчетов exclusively Russian, технические термины как есть

3. **ГЛОБАЛЬНОЕ ПРИЛОЖЕНИЕ** — настройки применяются ко всем cron-job'ам, конфиг в SKILL.md

4. **ФОРМАТ ФАЙЛА** — always `.md`, заголовок `# Отчет ...`, дата `ДД.MM.ГГГГ ЧЧ:ММ:СС`, разделы `## Название`
---