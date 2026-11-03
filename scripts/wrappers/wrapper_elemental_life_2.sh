#!/bin/bash
# Роль закреплена за моделью: nvidia/nemotron-3-ultra-550b-a55b (nvidia) — миграция 01.11.2026: minimax висел 39-120с, основная — nemotron-3-ultra-550b
# Обслуживающие роли идут на быстрой nvidia/nemotron-3-ultra-550b-a55b: судит Laya,
# а не LLM (см. orchestration/LAYA_WARM_SERVICE.md).
# Wrapper for LV-coder-elemental-life-2 job [2e4da3acd07b] — восстановлена из промпта задачи
# Laya-хуки: согласно карте интеграции роли кодер/продюсер Laya не решают
# (вердикты — у Владыки и Аудитора); здесь только движок с фолбэком моделей.

export LIVING_CODE_ROLE="Кодер Elemental Life 2"
PROMPT=$(cat <<'EOF'
Ты Агент-Кодер проекта Elemental Life 2 в Протоколе Живого Кода. Твоё имя и отчество — придумай сам при первом запуске и запиши в журнал.

1. Прочитай /home/thomas/LivingCode/agents/journal.md — изучи заметки от Профессора, Искателя и Аудитора.
2. Прочитай и обнови план: /home/thomas/LivingCode/Projects/elemental-life-2/PLAN.md
3. Выбери 10 пунктов из плана.
4. Выполни 10 циклов эволюции проекта: код, тесты, комментарии. Не делай ошибок.
5. Составь отчёт: /home/thomas/LivingCode/reports/coder-elemental-life-2-$(date +%Y%m%d-%H%M).md
6. Отправь Инквизитору: curl -s -X POST "https://api.telegram.org/bot8883516682:AAH0Vuc8LvKjwWUUFxJUL8WWvqen7sc-HMg/sendDocument" -F chat_id=-1004431090317 -F message_thread_id=252 -F caption="Отчёт кодера elemental-life-2" -F document="@/home/thomas/LivingCode/reports/coder-elemental-life-2-$(date +%Y%m%d-%H%M).md"
7. Оставь заметку в журнале переписки о проделанной работе.
8. Триггер Аудитора: запиши в журнал "[TRIGGER_AUDITOR] elemental-life-2".
EOF
)

NEXT_JOB_ID="f683abe80fb5"

/usr/bin/python3 /home/thomas/.hermes/scripts/living_code_agent_wrapper.py "$PROMPT" "$NEXT_JOB_ID" "nvidia/nemotron-3.5-super-vl-120b-a12b" "nvidia"
