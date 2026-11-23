#!/bin/bash
# Обёртка внешнего аудитора протокола Живого Кода (роль LV-cloud-auditor).
# Проверенный путь: веб-UI облачной модели с живой Google-сессией.
#   1) свежий бандл кода протокола
#   2) аудит в браузере (Gemini/Claude/Grok) — ответ сохраняется в reports/
#   3) машинная сверка -> дефект-реестр -> вердикт (audit_cycle refresh)
set -o pipefail
ORC=/home/thomas/LivingCode/orchestration
SCR=$ORC/scripts
WORK=/home/thomas/.hermes/cache/scratch/audit
REPORTS=/home/thomas/LivingCode/reports
mkdir -p "$WORK" "$REPORTS"
export PATH=$HOME/build/npm-global/bin:$PATH

PROVIDER=${AUDIT_PROVIDER:-gemini}
WAIT=${AUDIT_WAIT:-540}
TS=$(date +%Y-%m-%d-%H%M)
OUT="$REPORTS/protocol-auditor-$TS.md"
BUNDLE="$WORK/protocol-bundle.txt"

# 1) бандл
# Файлы про ключи/секреты вызывают safety-отказ Gemini -> исключаем их из бандла
python3 "$SCR/build_audit_bundle.py" --out "$BUNDLE" \
  --exclude '*key*' --exclude '*secret*' --exclude 'state/*' \
  || { echo "[audit] не собрал бандл"; exit 3; }

# 2) аудит: proven-путь — чанковая инъекция текстом в Gemini.
#    Файлы Gemini читает частично, поэтому код режется на чанки ~110 КБ,
#    каждый уходит отдельным чатом (gemini_chunked_audit.py).
rm -f "$WORK"/gemini_chunk_*.md
AUDIT_WORK="$WORK" AUDIT_BUNDLE="$BUNDLE" AUDIT_FULL="gemini_audit_full.md" \
  python3 "$SCR/gemini_chunked_audit.py"
rc=$?
FULL="$WORK/gemini_audit_full.md"
if [ ! -s "$FULL" ]; then
  echo "[AUDIT_CYCLE] $(date '+%F %H:%M') — сводного отчёта нет (rc=$rc)" \
    >> /home/thomas/LivingCode/agents/journal.md
  exit 2
fi
cp "$FULL" "$OUT"
echo "[audit] сводный отчёт: $OUT ($(stat -c %s "$OUT") байт)"

# 2b) резервный путь — ТОЛЬКО если чанковый не дал отчёта (иначе перепишет хороший)
if [ ! -s "$OUT" ]; then
COOKIE_DBS=(
  "/home/thomas/.config/Hermes/Partitions/hermes-preview/Cookies"
  "/home/thomas/.config/google-chrome/Cookies"
)
rc=4
for DB in "${COOKIE_DBS[@]}"; do
  [ -f "$DB" ] || continue
  echo "[audit] источник кук: $DB"
  python3 "$SCR/cloud_audit_session.py" \
    --provider "$PROVIDER" \
    --cookies-db "$DB" \
    --domains .google.com accounts.google.com \
    --bundle "$BUNDLE" \
    --prompt "$ORC/prompts/cloud_audit_prompt.md" \
    --out "$OUT" \
    --wait "$WAIT"
  rc=$?
  [ $rc -eq 0 ] && break
  echo "[audit] источник $DB не дал аудита (rc=$rc), пробую следующий"
done
fi
if [ ! -s "$OUT" ]; then
  echo "[AUDIT_CYCLE] $(date '+%F %H:%M') provider=$PROVIDER session_rc=$rc — отчёта нет" \
    >> /home/thomas/LivingCode/agents/journal.md
  exit 2
fi

# 3) сверка -> реестр -> вердикт
python3 "$SCR/audit_cycle.py" refresh --skip-mirror
rc2=$?
echo "[AUDIT_CYCLE] $(date '+%F %H:%M') provider=$PROVIDER session_rc=$rc cycle_rc=$rc2 report=$OUT" \
  >> /home/thomas/LivingCode/agents/journal.md
exit $rc2
