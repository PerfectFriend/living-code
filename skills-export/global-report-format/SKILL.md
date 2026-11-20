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

5. **ПУТЬ И ИМЯ** — отчёт живёт в `.hermes/reports/` проекта: `YYYY-MM-DD-HHMM-<slug>.md` (время в имени — когда за день выходит второй или переписанный отчёт; при одном отчёте за день хватает даты). Пишем `write_file`, отдаём `MEDIA:/absolute/path.md`, в чат — 2-3 строки выжимки.

5a. **ДВА ДОМА — ТОЛЬКО КОГДА ОТЧЁТ ОБЯЗАН ЖИТЬ В РЕПОЗИТОРИИ.** Отчёты, которые должны ехать вместе с кодом (письмо аудиторам, readiness-ревью, аудит-брифинг), лежат в документации проекта (`docs/audits/<date>-<slug>.md`) и КОММИТЯТСЯ — это их каноническая копия. В `.hermes/reports/` их НЕ дублировать: две копии разъезжаются, и аудитор читает устаревшую. В Telegram такой отчёт уходит как вложение той же закоммиченной копии (`MEDIA:`), а не отдельного файла. Для обычных cron/системных отчётов действует п.5 как есть.

6. **ПЕРЕИМЕНОВАНИЕ ТРЕБУЕТ ПЕРЕЧИТЫВАНИЯ.** После `mv старого.md новым.md` `write_file` откажет («exists but this task has not seen its full current content»): прочитать файл ЦЕЛИКОМ (`read_file` без offset/limit), затем писать; точечные правки — `patch`, чтобы не терять несвязанные изменения. Копия из чата и резюме текущим содержимым не считаются.

6a. **ПИСЬМО АУДИТОРАМ — ФОРМАТ ЭТОТ, СОДЕРЖАНИЕ ДРУГОЕ.** Файл, путь, коммит и доставка — по пп. 4–5a; содержание брифа (привязка к конкретному коммиту, блок «что изменилось», приоритеты проверки, список «повторно не проверять», squash-артефакт вместо `git clone`, перечень секретов и статус ротации) — по скиллу `external-audit-handoff`.

7. **СЕКРЕТЫ В ОТЧЁТЕ — ТОЛЬКО МАСКОЙ** (`[REDACTED]`): токены, пароли, ключи в текст отчёта не попадают — файл пересылается и хранится.
---