#!/bin/bash
# Обёртка внешнего аудитора протокола Живого Кода.
# Цикл: зеркало → headless-аудит моделью → машинная сверка → дефект-реестр → вердикт.
# Запускается кроном LV-cloud-auditor (роль в orchestration/roster.json).
set -o pipefail
DIR=/home/thomas/LivingCode/orchestration/scripts
export LIVING_CODE_ROLE="Внешний аудитор"
MODEL=${AUDIT_MODEL:-stepfun-ai/step-5-preview}
BUDGET=${AUDIT_BUDGET:-1500}
export LIVING_CODE_CRON_BUDGET="$BUDGET"
unset LIVING_CODE_TELEGRAM

/usr/bin/python3 "$DIR/audit_cycle.py" refresh --model "$MODEL" --budget "$BUDGET"
rc=$?

TS=$(date '+%F %H:%M')
echo "[AUDIT_CYCLE] $TS rc=$rc model=$MODEL" >> /home/thomas/LivingCode/agents/journal.md
exit $rc
