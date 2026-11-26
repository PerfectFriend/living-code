#!/usr/bin/env bash
# 26.11.2026 — расширение swap после OOM-kill (hermes-worker-cron scope, ядро кильнуло Hermes/chrome).
# Текущий swap: /swapfile 512M и ПОЛНОСТЬЮ занят. Добавляем ещё 4G.
# Запуск от thomas: bash fix_oom_swap.sh  (потребует пароль sudo один раз).
set -euo pipefail
SWAP2=/swapfile4g
if [ -f "$SWAP2" ] && swapon --show | grep -q "$SWAP2"; then
  echo "[ok] $SWAP2 уже активен"
else
  sudo fallocate -l 4G "$SWAP2"
  sudo chmod 600 "$SWAP2"
  sudo mkswap "$SWAP2"
  sudo swapon "$SWAP2"
  grep -q "$SWAP2" /etc/fstab || echo "$SWAP2 none swap sw 0 0" | sudo tee -a /etc/fstab >/dev/null
  echo "[ok] $SWAP2 подключён и прописан в fstab"
fi
# поднимаем swappiness, чтобы ядро активнее сбрасывало анонимную память в swap
sudo sysctl -w vm.swappiness=60 >/dev/null 2>&1 || true
grep -q 'vm.swappiness' /etc/sysctl.conf || echo 'vm.swappiness=60' | sudo tee -a /etc/sysctl.conf >/dev/null || true
# сброс page cache (освобождает ~2-3G под приложения)
sync
[ "$(id -u)" = "0" ] && echo 3 > /proc/sys/vm/drop_caches || echo 3 | sudo tee /proc/sys/vm/drop_caches >/dev/null
echo '=== итог:'
free -h
swapon --show
