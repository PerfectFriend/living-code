#!/bin/bash
# Роль закреплена за моделью: stealth/space-bunny-alpha (openrouter) — фолбэк: NVIDIA-четвёрка
# Обслуживающие роли идут на быстрой deepseek-v4.1-flash: судит Laya,
# а не LLM (см. orchestration/LAYA_WARM_SERVICE.md).
# Wrapper for LV-producer job [3afe931bdf6c] — восстановлена из промпта задачи
# Laya-хуки: согласно карте интеграции роли кодер/продюсер Laya не решают
# (вердикты — у Владыки и Аудитора); здесь только движок с фолбэком моделей.

PROMPT=$(cat <<'EOF'
Ты Агент-Продюсер в Протоколе Живого Кода. Тебя триггерит Владыка Кода.

1. Прочитай /home/thomas/LivingCode/agents/journal.md — найди [TRIGGER_PRODUCER].
2. Изучи код проекта и журнал Владыки.
3. Подготовь код к публикации: обнови README.md, документацию.
4. Проверь готовность: весь код холодный + план эволюции выполнен на 100%?
   - ДА: создай промпты для Артиста и Музыканта, запиши в журнал "[TRIGGER_ARTIST] <project>" и "[TRIGGER_MUSICIAN] <project>"
   - НЕТ: пушь на локальный гитхаб как есть, без триггеров творческих агентов.
5. Пушь проект на локальный GitHub: cd /home/thomas/LivingCode/Projects/<project> && git add -A && git commit -m "Auto-deploy $(date)" && git push
6. Составь отчёт: /home/thomas/LivingCode/reports/producer-$(date +%Y%m%d-%H%M).md
7. Отправь Инквизитору: hermes send --to telegram "MEDIA:/home/thomas/LivingCode/reports/producer-$(date +%Y%m%d-%H%M).md"
EOF
)

NEXT_JOB_ID="None"

/usr/bin/python3 /home/thomas/.hermes/scripts/living_code_agent_wrapper.py "$PROMPT" "$NEXT_JOB_ID" "stealth/space-bunny-alpha" "openrouter"
