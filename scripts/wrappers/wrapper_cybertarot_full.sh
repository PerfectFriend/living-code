#!/bin/bash
# Wrapper for LV-coder-cybertarot-full job [e66796ccbbb4] — создан 01.11.2026 при ревизии протокола
# (в реестре задания для cybertarot-full не было). Модель роли: nvidia/nemotron-3.5-super-vl-120b-a12b (nvidia).
# nemotron-3-ultra-550b-a55b выведена из оборота 24.10.2026 (ЗАПРЕЩЕНА); minimax висел 39-120с.
# Laya-хуки: согласно карте интеграции роли кодер/продюсер Laya не решают
# (вердикты — у Владыки и Аудитора); здесь только движок с фолбэком моделей.

export LIVING_CODE_ROLE="Кодер CyberTarot Full"
PROMPT=$(cat <<'EOF'
Ты Агент-Кодер проекта CyberTarot Full (вторая версия CyberTarot) в Протоколе Живого Кода. Твоё имя и отчество — придумай сам при первом запуске и запиши в журнал.

1. Прочитай /home/thomas/LivingCode/agents/journal.md — изучи заметки от Профессора, Искателя и Аудитора.
2. Прочитай и обнови план: /home/thomas/LivingCode/Projects/cybertarot-full/EVOLUTION_PLAN.md (PLAN.md заведи рядом, если его нет).
3. Выбери ОДИН пункт из плана — самый важный и самый выполнимый за один запуск.
4. Выполни РОВНО ОДИН цикл эволюции проекта: код, тесты, комментарии. Не делай ошибок.
   Ограничения времени: у тебя примерно 45 минут. Обязательно:
   - держи КАЖДЫЙ цикл завершённым (код + тест + коммит), не бросай на полпути;
   - если времени не хватит — закоммить то, что гарантированно работает (пусть меньше), и опиши остаток в отчёте;
   - НИКОГДА не переходи к следующему пункту плана. Один запуск = один пункт = один цикл.
5. Составь отчёт: /home/thomas/LivingCode/reports/coder-cybertarot-full-$(date +%Y%m%d-%H%M).md
6. Отправь Инквизитору: curl -s -X POST "https://api.telegram.org/bot8883516682:AAH0Vuc8LvKjwWUUFxJUL8WWvqen7sc-HMg/sendDocument" -F chat_id=-1004431090317 -F message_thread_id=252 -F caption="Отчёт кодера cybertarot-full" -F document="@/home/thomas/LivingCode/reports/coder-cybertarot-full-$(date +%Y%m%d-%H%M).md"
7. Оставь заметку в журнале переписки о проделанной работе.
8. Триггер Аудитора: запиши в журнал "[TRIGGER_AUDITOR] cybertarot-full".
EOF
)

NEXT_JOB_ID="f683abe80fb5"

/usr/bin/python3 /home/thomas/.hermes/scripts/living_code_agent_wrapper.py "$PROMPT" "$NEXT_JOB_ID" "nvidia/nemotron-3.5-super-vl-120b-a12b" "nvidia"
