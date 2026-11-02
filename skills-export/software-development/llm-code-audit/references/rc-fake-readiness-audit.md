# RC / "done" claims and simulated-vs-real — copy-paste commands

Use when a repo declares itself RC / "all phases complete", or when the ask is
honest-vs-fake ("what is actually implemented, what is imitation"), and you must
verify before trusting the label or planning the next stage. Run from repo root.

## 1. Stub census (core holes)
```bash
# Python
grep -rn "NotImplementedError\|@abstractmethod" src/ --include="*.py" | grep -v "__pycache__" | wc -l
grep -rln "NotImplementedError\|@abstractmethod" src/ --include="*.py" | grep -v "__pycache__" | sort
# Go / TS analogues
grep -rn "panic(\"not implemented\")\|TODO\|FIXME" src/ --include="*.go" | wc -l
```

## 2. Infra reconciliation
```bash
# What the deploy expects vs what the code serves
sed -n '1,80p' docker-compose.yml          # healthcheck URLs, ports, depends_on
grep -rn "add_route\|@app\.\|@router\.\|/metrics\|/health" src/ | head   # real handlers?
```
If compose curls `/health` or exposes `:8081 /metrics` but no route exists → dead infra.

## 3. Coverage tooling present?
```bash
uv run python -c "import pytest_cov; print('cov OK')" 2>&1 | tail -1   # or: pip show pytest-cov
# If missing, install + measure:
uv add pytest-cov
uv run pytest tests/ --cov=src --cov-report=term-missing
```

## 4. Test import-reach
```bash
echo "src modules:    $(find src -name '*.py' | grep -v __pycache__ | wc -l)"
echo "imported once:  $(grep -rhoE 'from src[.a-z_]*|import src[.a-z_]*' tests/ | sed -E 's/ import.*//; s/from //' | sort -u | wc -l)"
```

## 5. Real smoke (server actually boots + serves)
```bash
export GODMODE_API_KEY="smoke-test-key"
uv run python -m src.api.server 127.0.0.1 8099 &   # background
sleep 4
curl -sS -o /dev/null -w "health HTTP %{http_code}\n" http://127.0.0.1:8099/health
curl -sS -H "X-API-Key: smoke-test-key" http://127.0.0.1:8099/api/v1/markets/abc/history \
     -o /tmp/h.json -w "endpoint HTTP %{http_code}\n"
kill %1
```

## 6. Simulation sweep (client apps: Flutter / Android / desktop)
```bash
# Theatre handlers: dead buttons, snackbar-only "actions"
grep -rnE "onPressed: *\(\) *\{ *\}|onTap: *\(\) *\{ *\}|onPressed: *null" lib/ | head
grep -rnE "SnackBar\(" lib/ui/ | head          # then read each: real effect or a promise?
# Real transport vs an in-memory loop wearing its name
grep -rnE "WebSocket|HttpServer\.bind|Socket\.connect|RawDatagramSocket" lib/ | head
grep -rniE "MemoryTransport|FakeTransport|MockTransport|Loopback" lib/ test/ | head
# Seeded demo data / static counters standing in for state
grep -rniE "seeded|initialContacts|sample.*contact|demo.*list" lib/ | head
# Dependency declared in pubspec but never imported = dead weight
for p in pointycastle cryptography flutter_secure_storage; do echo "$p: $(grep -rn "package:$p" lib/ | wc -l)"; done
```
A click must be followed to its effect: store write, socket open, file on disk. Commented-out
code or a TODO in the handler instead of the call is the finding — an empty body is FAKE.

## 7. Test-suite honesty census (green != proof)
```bash
for f in test/*.dart; do printf "%4s %s\n" "$(grep -c 'expect(' $f)" "$f"; done | sort -rn | head
cat test/*.dart | grep -c 'expect('                    # total asserts
grep -rn 'skip:' test/ ; grep -rnE 'expect\(true\)|expect\(1, 1\)' test/
grep -rnE 'try \{|catch \(_?\)' test/ | head           # catch swallowing the failure
```
- Few asserts per test (only "renders" / "is not null") = WEAK, not REAL.
- A tautological test (expected value produced by the code under test) proves nothing.
- Tests that swap the component for an in-memory double prove *the double* works — check the
  same behaviour also has one live-socket or on-device path.
- Strongest artifact available: an on-device round trip you ran yourself.
  `flutter test integration_test/<probe>.dart -d linux` then quote the `All tests passed!`.

## 8. Packaged-artifact authenticity ("packaging / CI works" claims)
```bash
file dist/*.apk dist/*.tar.gz             # real APK/gzip, not renamed archives
unzip -l dist/*-universal.apk | tail -3   # entry count
unzip -l dist/*-universal.apk | grep -cE 'lib/.*\.so|classes.*\.dex'   # native + dalvik present
cd dist && sha256sum -c SHA256SUMS.txt    # every line must print OK
```
Then read the workflow yourself: CI that builds packages but has no test job proves "it
packages", not "it passes" — say exactly that instead of granting the green badge.

## Verdict pattern
- Facade works + core empty → say "facade works, core empty", do NOT trust the RC tag.
- Honest "no data yet" states (e.g. calibration `available: false`) are GOOD — they
  prove the author didn't fabricate numbers. Prefer that over a boast.
- A feature whose name promises more than its mechanism (a "call" that only opens a
  socket, a "sync" that only reads local disk) is a *prose* finding: report it where the
  claim lives, and do not downgrade the working code that sits behind it.
