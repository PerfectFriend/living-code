#!/usr/bin/env bash
# verify-sdk-build.sh — проверка сборки SDK
# Запускается из корня PXNode/android-sdk/

set -euo pipefail

echo "=== Compile Debug Kotlin ==="
if ! gradle compileDebugKotlin --console=plain 2>&1 | grep -q "e:"; then
    echo "✅ compileDebugKotlin: OK"
else
    echo "❌ compileDebugKotlin: FAILED"
    exit 1
fi

echo "=== Assemble Debug AAR ==="
if gradle assembleDebug --console=plain 2>&1 | grep -q "BUILD SUCCESSFUL"; then
    echo "✅ assembleDebug: OK"
else
    echo "❌ assembleDebug: FAILED"
    exit 1
fi

echo "=== Check AAR artifacts ==="
AAR_COUNT=$(find build/outputs/aar/ -name "*.aar" | wc -l)
if [ "$AAR_COUNT" -ge 2 ]; then
    echo "✅ AAR artifacts: $AAR_COUNT found (minimum 2 expected: keyboard + transport)"
else
    echo "❌ AAR artifacts: only $AAR_COUNT found, expected at least 2"
    exit 1
fi

echo "=== Run Keyboard Unit Tests ==="
TEST_COUNT=$(gradle :keyboard:testDebugUnitTest --console=plain 2>&1 | grep -oP '\d+ tests completed' | head -1 || echo "0")
if [ "${TEST_COUNT:-0}" -ge 22 ]; then
    echo "✅ Keyboard tests: $TEST_COUNT passed"
else
    echo "❌ Keyboard tests: only $TEST_COUNT passed, expected minimum 22"
    exit 1
fi

echo "=== Run Transport Unit Tests ==="
TRANSPORT_TESTS=$(gradle :transport-sdk:testDebugUnitTest --console=plain 2>&1 | grep -oP '\d+ tests completed' | head -1 || echo "0")
if [ "${TRANSPORT_TESTS:-0}" -ge 82 ]; then
    echo "✅ Transport tests: $TRANSPORT_TESTS passed"
else
    echo "❌ Transport tests: only $TRANSPORT_TESTS passed, expected minimum 82"
    exit 1
fi

echo ""
echo "🎉 All SDK checks passed!"
exit 0