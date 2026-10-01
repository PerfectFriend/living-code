#!/bin/bash
# monitor_llm_keys.sh — health-check ключей LLM-провайдеров (крон key-rotation, каждые 30 мин).
# Восстановлен 01.10.2026: прежний скрипт исчез вместе с конфигом.
# Проверяет: количество ключей в пулах, живость провайдеров, дубликаты. Падает (exit 1)
# только когда пул пуст — модель тогда недоступна протоколу.
set -uo pipefail

H="$HOME/.hermes"
OUT=()
FAIL=0

log() { printf '[key-rotation] %s\n' "$*"; OUT+=("$*"); }

# ── 1. Пулы ключей из auth.json ────────────────────────────────────────────
python3 - "$H/auth.json" <<'PY' 2>/dev/null
import json, sys, collections
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    print("auth.json не читается")
    sys.exit(0)
pools = d.get("pools") or d.get("credential_pools") or {}
if isinstance(pools, dict):
    for name, pool in pools.items():
        keys = pool.get("keys") or pool.get("credentials") or []
        print(f"пул {name}: {len(keys)} ключ(ей)")
else:
    print(f"пулов: {len(pools)}")
PY
AUTH_SUMMARY=$(python3 - "$H/auth.json" <<'PY' 2>/dev/null
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    pools = d.get("pools") or d.get("credential_pools") or {}
    if isinstance(pools, dict):
        lines = [f"{n}:{len(p.get('keys') or p.get('credentials') or [])}" for n, p in pools.items()]
        print("пулы: " + ", ".join(lines) if lines else "пулов нет")
    else:
        print(f"пулов: {len(pools)}")
except Exception:
    print("auth.json не читается")
PY
)
[ -n "$AUTH_SUMMARY" ] && log "$AUTH_SUMMARY"

# ── 2. Дубликаты ключей в .env ─────────────────────────────────────────────
if [ -f "$H/.env" ]; then
    DUP=$(grep -oE '^[A-Z_]+_API_KEY' "$H/.env" | sort | uniq -d | head -n 5)
    if [ -n "$DUP" ]; then
        log "⚠️  дубликаты ключей в .env: $DUP"
    else
        log "дубликатов ключей нет"
    fi
fi

# ── 3. Живость активного провайдера протокола (Space Bunny / OpenRouter) ───
OR_KEY=$(grep -oP 'OPENROUTER_API_KEY=\K.*' "$H/.env" 2>/dev/null | head -n 1 | tr -d '"' | tr -d "'")
if [ -n "$OR_KEY" ]; then
    CODE=$(curl -s -m 15 -o /dev/null -w '%{http_code}' https://openrouter.ai/api/v1/models \
        -H "Authorization: Bearer $OR_KEY")
    if [ "$CODE" = "200" ]; then
        log "openrouter: ok (HTTP 200) — Space Bunny доступен"
    else
        log "⚠️  openrouter: HTTP $CODE — ключ/сеть? Фолбэк: NVIDIA-четвёрка"
        FAIL=1
    fi
else
    log "⚠️  OPENROUTER_API_KEY нет в .env — Space Bunny недоступен, фолбэк NVIDIA"
    FAIL=1
fi

# ── 4. Итог: пул пуст = падение (exit 1), иначе pass ───────────────────────
if [ "$FAIL" = "1" ]; then
    log "СТАТУС: FAIL — провайдер недоступен"
    exit 1
fi
log "СТАТУС: ok"
exit 0
