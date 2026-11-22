#!/usr/bin/env bash
# model_purge_sweep.sh — проверить, что модель удалена из всех слоёв протокола.
# Использование: bash model_purge_sweep.sh <model-id>
# Печатает счётчик совпадений по каждому слою; exit 1, если в АКТИВНЫХ слоях есть совпадения.
set -uo pipefail

MODEL="${1:?usage: model_purge_sweep.sh <model-id>}"
REPO="${LV_REPO:-/home/thomas/LivingCode/orchestration}"
H="${HERMES_HOME:-/home/thomas/.hermes}"
fail=0

count_hits() { # $1 = label, $2 = "file|dir" (file — grep -c, dir — grep -rl | wc -l)
  local label="$1" target="$2" n
  if [ ! -e "$target" ]; then
    printf '%-46s — нет пути\n' "$label"; return 0
  fi
  if [ -d "$target" ]; then
    n=$(grep -rIl --exclude-dir=.git -- "$MODEL" "$target" 2>/dev/null | wc -l | tr -d ' ')
  else
    n=$(grep -c -- "$MODEL" "$target" 2>/dev/null || echo 0)
  fi
  if [ "${n:-0}" -gt 0 ]; then
    printf '%-46s %s СОВПАДЕНИЙ  <-- проверить\n' "$label" "$n"; fail=1
  else
    printf '%-46s 0\n' "$label"
  fi
}

echo "=== Свип модели: $MODEL ==="
echo "--- активные слои (должно быть 0) ---"
count_hits "конфиг Hermes (config.yaml)"        "$H/config.yaml"
count_hits "реестр кронов (jobs.json)"           "$H/cron/jobs.json"
count_hits "состояние квот провайдера"           "$H/cron/lv_provider_budget.json"
count_hits "движок протокола"                    "$REPO/scripts/living_code_agent_wrapper.py"
count_hits "гейт ростера"                        "$REPO/scripts/check_roster.py"
count_hits "документация протокола"              "$REPO/docs"
count_hits "зеркало реестра в репо"              "$REPO/jobs/jobs.json"
count_hits "копия конфига в репо"                "$REPO/hermes-config/config.yaml"
count_hits "экспорт скиллов в репо"              "$REPO/skills-export"
count_hits "скиллы активного профиля"            "$H/skills"
count_hits "журналы inference-чеков"             "$REPO/logs/inference"

echo "--- чужие профили (НЕ править без прямого указания владельца) ---"
for d in "$H"/profiles/*/; do
  [ -d "$d" ] || continue
  n=$(grep -rIl --exclude-dir=.git -- "$MODEL" "$d" 2>/dev/null | wc -l | tr -d ' ')
  [ "${n:-0}" -gt 0 ] && printf '%-46s %s совпадений — сообщить владельцу\n' "$(basename "$d")" "$n"
done

echo
if [ "$fail" -eq 0 ]; then
  echo "ИТОГ: в активных слоях совпадений нет."
else
  echo "ИТОГ: есть совпадения в активных слоях — см. строки выше."
fi
exit "$fail"
