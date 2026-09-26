#!/usr/bin/env bash
# verify-monitor-cleanup.sh — check that no royal/liberty/stmaria remnants remain
set -euo pipefail

echo "=== Checking for royal/liberty/stmaria remnants ==="

# 1. Go code (excluding BIP39 wordlist)
count=$(grep -rn -iE "royal|liberty|stmaria|kingdom|corol" \
  internal/ cmd/ scripts/ 2>/dev/null \
  --include="*.go" --include="*.py" --include="*.sh" | grep -v bip39 | wc -l)
echo "Go/Python/Shell remnants: $count"

# 2. Systemd units
royal_units=$(find systemd/ -name "*.service" 2>/dev/null | xargs grep -l -i royal 2>/dev/null | wc -l)
echo "Royal systemd units: $royal_units"

# 3. Docker
royal_docker=$(grep -rn -iE "royal" docker/startup.sh 2>/dev/null | wc -l)
echo "Docker royal lines: $royal_docker"

# 4. Dashboard guide
guide_royal=$(grep -c -iE "royal|stmaria" docs/USER-GUIDE-RU.md 2>/dev/null || echo 0)
echo "Guide royal lines: $guide_royal"

# 5. Monitor branding
mon_royal=$(grep -c -iE "royal" ~/bin/node-monitor.py 2>/dev/null || echo 0)
echo "Monitor royal lines: $mon_royal"

# 6. Any royal.enabled file
enabled_files=$(find / -name "royal.enabled" 2>/dev/null | wc -l)
echo "royal.enabled files: $enabled_files"

# 7. Radio station IDs
radio_liberty=$(grep -rn "liberty-voice\|Liberty Voice" --include="*.go" --include="*.html" . 2>/dev/null | grep -v bip39 | wc -l)
echo "Liberty radio IDs: $radio_liberty"

echo ""
if [ "$count" = "0" ] && [ "$royal_units" = "0" ] && [ "$royal_docker" = "0" ] && \
   [ "$guide_royal" = "0" ] && [ "$mon_royal" = "0" ] && [ "$enabled_files" = "0" ] && \
   [ "$radio_liberty" = "0" ]; then
  echo "✅ ALL CLEAN — no kingdom/royal/liberty/stmaria remnants found."
else
  echo "⚠️  Some remnants remain — review the counts above."
  exit 1
fi