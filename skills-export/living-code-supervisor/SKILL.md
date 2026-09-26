---
name: living-code-supervisor
description: Living Code supervisor managing cron jobs and reports
version: 1.0.0
---
# Living Code Supervisor Skill

Manages the Living Code Ecosystem supervisor system, which monitors cron jobs, analyzes telemetry, tunes the Living Code Protocol, and generates reports in Russian language only as file attachments.

## When to use
Use when you need to manage, fix, or understand the Living Code Ecosystem supervisor system, including:
- Fixing cron job wrapper script quoting issues
- Updating model preferences in living_code_agent_wrapper.py
- Ensuring reports generate in Russian language only
- Sending reports as file attachments (MEDIA:/) not text messages
- Troubleshooting supervisor-related cron job failures

## Key Components

### 1. Living Code Supervisor Script
- File: `/home/thomas/.hermes/scripts/living-code-supervisor.py`
- Responsible for generating supervisor reports in Russian language only
- Sends reports as file attachments via `hermes send --to telegram "MEDIA:/path/to/report.md"`
- Never sends plain text messages for reports

### 2. Cron Job Wrapper Scripts
- Files: `/home/thomas/.hermes/scripts/wrappers/wrapper_*.sh`
- Must use proper quoting to avoid `unexpected EOF while looking for matching "'` errors
- Use heredoc or single quotes for multi-line PROMPT variables
- Correct format:
  ```bash
  PROMPT="Ты Агент-Аудитор в Протоколе Живого Кода. Твоё имя и отчество — придумай сам при первом запуске и запиши в журнал.

  1. Прочитай /home/thomas/LivingCode/agents/journal.md — изучи заметки от Профессора, Искателя и Кодеров.
  2. Прочитай и обнови план аудита: /home/thomas/LivingCode/PLAN_AUDIT.md
  3. Выбери 10 пунктов из плана аудита.
  4. Выполни 10 циклов аудита проектов: проверь код, тесты, документацию. Не делай ошибок.
  5. Составь отчёт: /home/thomas/LivingCode/reports/auditor-$(date +%Y%m%d-%H%M).md
  6. Отправь Инквизитору: hermes send --to telegram \"MEDIA:/home/thomas/LivingCode/reports/auditor-$(date +%Y%m%d-%H%M).md\"
  7. Оставь заметку в журнале переписке о проделанной работе, обратившись по имени к Владыке.
  8. Триггер Владыки: запиши в журнал \"[TRIGGER_LORD] lord-of-code\"."
  NEXT_JOB_ID="12aa48017088"
  MODEL="nvidia/nemotron-3-super-120b-a12b"
  PROVIDER="nvidia"
  /home/thomas/.hermes/scripts/living_code_agent_wrapper.py "$PROMPT" "$NEXT_JOB_ID" "$MODEL" "$PROVIDER"
  ```

### 3. Living Code Agent Wrapper
- File: `/home/thomas/.hermes/scripts/living_code_agent_wrapper.py`
- Fallback chain should prioritize working models:
  ```python
  fallback_chain = [
      ('nvidia/nemotron-3-super-120b-a12b', 'nvidia'),  # Primary working model
      ('nvidia/nemotron-3.5-lightning-30b-a3b', 'nvidia'),  # Secondary fallback
      # ... other fallbacks
  ]
  ```
- First model in chain should be the one confirmed working by user

### 4. Report Generation
- All reports must be in Russian language only
- All reports must be sent as file attachments, never plain text
- Report filename format: `report_type_$(date '+%Y%m%d_%H%M%S').md`
- Example: `llm_keys_20260818_093345.md`

### 5. Common Fixes Applied
- Fixed wrapper_auditor.sh and wrapper_producer.sh quoting issues
- Updated living_code_agent_wrapper.py fallback chain to prioritize nvidia/nemotron-3-super-120b-a12b
- Fixed living-code-supervisor.py report generation to output Russian only
- Fixed monitor_llm_keys.sh to send reports as file attachments with Russian content
- All cron jobs updated to use model nvidia/nemotron-3-super-120b-a12b

## Verification Steps
1. Check cron job runs successfully: `hermes cron run <job_id>`
2. Verify report generated in Russian: `ls -l /home/thomas/.hermes/reports/ | head -5`
3. Confirm report is file attachment: `hermes send --to telegram "MEDIA:/home/thomas/.hermes/reports/latest_report.md"`
4. Check no plain text messages are sent for reports

## Troubleshooting
- If seeing "unexpected EOF while looking for matching '"': Fix wrapper script quoting
- If seeing HTTP 404 errors: Verify model name in living_code_agent_wrapper.py fallback chain
- If seeing "has no model configured": Ensure cron job has --model and --provider set
- If reports are English: Check report generation script for Russian language output
- If reports are text not files: Verify hermes send uses "MEDIA:" prefix

## References
- Living Code Ecosystem documentation: /home/thomas/LivingCode/
- Scripts location: /home/thomas/.hermes/scripts/
- Wrappers location: /home/thomas/.hermes/scripts/wrappers/
- Reports location: /home/thomas/.hermes/reports/