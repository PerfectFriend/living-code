#!/bin/bash
# Поднимает все гейтвеи Hermes разом (все профили).
# Запуск: bash ~/.hermes/scripts/start-all-gateways.sh

set -euo pipefail

HERMES_BIN="$HOME/.local/bin/hermes"
PROFILES_DIR="$HOME/.hermes/profiles"
LOG_DIR="$HOME/.hermes/logs"

mkdir -p "$LOG_DIR"

# Список профилей: default + всё из profiles/
PROFILES=("default")
for d in "$PROFILES_DIR"/*/; do
    name=$(basename "$d")
    [[ "$name" != "default" ]] && PROFILES+=("$name")
done

echo "Поднимаю гейтвеи: ${PROFILES[*]}"

for p in "${PROFILES[@]}"; do
    # Проверяем, не запущен ли уже (default без --profile, остальные с ним)
    if pgrep -f "hermes_cli.main.*--profile $p gateway run" >/dev/null 2>&1 || \
       { [[ "$p" == "default" ]] && pgrep -f "hermes_cli.main gateway run" >/dev/null 2>&1; }; then
        echo "  [skip] $p already running"
        continue
    fi

    LOG="$LOG_DIR/gateway-$p.log"
    if [[ "$p" == "default" ]]; then
        nohup "$HERMES_BIN" gateway run >"$LOG" 2>&1 &
    else
        nohup "$HERMES_BIN" --profile "$p" gateway run >"$LOG" 2>&1 &
    fi
    echo "  [start] $p (log: $LOG)"
    sleep 2
done

echo "Готово. Статус:"
"$HERMES_BIN" gateway list
