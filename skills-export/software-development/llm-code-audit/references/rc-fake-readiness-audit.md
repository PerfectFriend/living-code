# RC / "done" claim audit — copy-paste commands

Use when a repo declares itself RC / "all phases complete" and you must verify
before trusting the label or planning the next stage. Run from repo root.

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

## Verdict pattern
- Facade works + core empty → say "facade works, core empty", do NOT trust the RC tag.
- Honest "no data yet" states (e.g. calibration `available: false`) are GOOD — they
  prove the author didn't fabricate numbers. Prefer that over a boast.
