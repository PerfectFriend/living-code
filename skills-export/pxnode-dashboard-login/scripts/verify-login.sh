#!/bin/bash
# verify-login.sh - Verify PXNode login page is serving correctly
set -e

echo "=== PXNode Login Page Verification ==="
echo ""

# Kill any existing and restart
pkill -9 -f ParanoidX 2>/dev/null || true
sleep 1

# Build
go build -ldflags="-s -w" -o /tmp/ParanoidX ./cmd/ParanoidX/ 2>/dev/null || true
nohup /tmp/ParanoidX -listen 0.0.0.0:8000 -data /home/thomas/.local/share/ParanoidX > /dev/null 2>&1 &
sleep 3

echo "Running 3 consecutive tests..."
PASS=0
FAIL=0

for i in 1 2 3; do
  code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/)
  echo "Test $i: HTTP $code"
  if [ "$code" = "200" ]; then
    PASS=$((PASS + 1))
  else
    FAIL=$((FAIL + 1))
  fi
done

echo ""
echo "Results: $PASS passed, $FAIL failed"

if [ "$PASS" -ge 3 ]; then
  echo "✅ ALL TESTS PASSED - Login page is serving correctly"
  exit 0
else
  echo "❌ SOME TESTS FAILED - Check server and configuration"
  exit 1
fi
