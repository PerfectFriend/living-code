#!/usr/bin/env bash
# Assert: no unwrap/expect in Rust LIBRARY code paths (goal: panic-free library).
#
# Test modules (#[cfg(test)]) are allowed to unwrap — a failing assertion there
# is how a broken test reports itself. Everything before the first #[cfg(test)]
# marker in a library source file is production code and must not panic on
# unexpected input.
#
# Usage:  bash scripts/check_no_unwrap.sh [crate-root]
# Exit:   0 = clean, 1 = violations found (with file:line listing).
set -u
ROOT="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT" || { echo "FAIL: cannot cd to $ROOT"; exit 1; }

fail=0
for f in src/*.rs; do
  [ -f "$f" ] || continue
  # Production prefix = lines before the first #[cfg(test)] marker.
  ct=$(grep -n '#\[cfg(test)\]' "$f" | head -1 | cut -d: -f1)
  [ -z "$ct" ] && ct=$(wc -l < "$f")
  hits=$(sed -n "1,${ct}p" "$f" | grep -nE '\.unwrap\(\)|\.expect\(')
  if [ -n "$hits" ]; then
    n=$(printf '%s\n' "$hits" | wc -l)
    echo "$f: $n unwrap/expect in library code"
    printf '%s\n' "$hits" | sed 's/^/    /'
    fail=1
  fi
done

if [ "$fail" != "0" ]; then
  echo "FAIL: library code must not unwrap/expect"
  exit 1
fi
echo "OK: no unwrap/expect in library code"
