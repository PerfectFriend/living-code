# Python / FastAPI Audit Checklist — grep patterns & DB probes

Companion to audit-checklist.md (Go-focused). Use for Python repos: FastAPI/Flask backends, Telegram-bot cores, React frontends.

## 1. WebSocket without auth (very common, CRITICAL)
```
grep -rn "websocket" --include=*.py app/ | grep -i "route\|endpoint"
grep -rn "manager.connect\|await websocket.accept" --include=*.py
```
Check the handler body: if it calls `accept()`/`connect()` WITHOUT decoding a JWT first → anyone can subscribe to all events.
Frontends often SEND `?token=` in the URL — verify server-side validation exists:
```
grep -rn "token=" web-dashboard/src --include=*.tsx --include=*.ts   # client side
grep -rn "decode_token\|verify.*token" app/api/v1/endpoints/websocket.py  # must exist!
```

## 2. JWT fallback to default secret (CRITICAL)
```
grep -rn "HS256\|jwt_secret\|change-me" --include=*.py
```
Pattern: `if private_key: RS256 else jwt.encode(payload, settings.jwt_secret_key, "HS256")` with `jwt_secret_key = "change-me-in-production"` in config.py → full token forgery.

## 2.5 Encryption fail-open (HIGH — found in SuperGuard review 2026-08-26)
```
grep -rn "except Exception" app/core/encryption.py
grep -rn "return encrypted\|return value" app/core/encryption.py   # decrypt() swallowing errors?
grep -rn "generate_key\|Fernet.generate" app/core/                 # key born at runtime = dies on restart
```
Patterns: (a) `decrypt()` catches Exception and returns the CIPHERTEXT as-is ("legacy fallback") → after key loss system silently hands back garbage passwords instead of failing. Demand fail-closed: raise on decrypt error. (b) Fernet key auto-generated on first run and only printed to stdout → all encrypted data unreadable after restart unless operator copied it to .env in time. Flag: require explicit key env var or refuse-to-start with loud warning.

## 2.6 Dead default secrets (config field declared but unused)
```
grep -rn "change-me\|secret_key.*default" app/core/config.py       # declared...
grep -rn "settings.jwt_secret_key" app/                            # ...but actually used anywhere?
```
A config secret referenced nowhere is an attractor for future misuse AND a false alarm in audits — recommend deletion, not just rotation.

## 3. Plaintext secrets in the database (HIGH)
Inspect SQLite directly — ORM code won't show you what's stored:
```python
import sqlite3
con = sqlite3.connect('app.db')
print([r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")])
for row in con.execute("SELECT name, config FROM actuators"): print(row)  # Tuya local_key in plaintext?
print(con.execute("SELECT COUNT(*), SUM(revoked_at IS NULL) FROM refresh_tokens").fetchone())
```

## 4. Open registration + missing RBAC (HIGH)
```
grep -n "register" app/api/v1/endpoints/auth.py        # invite/admin check present?
grep -rn "is_superuser\|require_role\|require_admin" app/api/v1/endpoints/*.py | head
```
If every endpoint only has `Depends(get_current_user)` and no role gate on mutations → any registered user controls cameras/plugs/rules.

## 5. Hardcoded secrets in source
```
grep -rnE "(token|password|api_key|secret)\s*=\s*['\"][A-Za-z0-9_-]{8,}['\"]" . --include=*.py --include=*.ts --include=*.tsx | grep -v node_modules
```
Also: `.env` files tracked in git (`git ls-files | grep -i env` — only *.example allowed), secret copies inside junk dirs.

## 6. Missing rate limiting / token hygiene
```
grep -rni "slowapi\|limiter\|rate.limit" app/
```
No hits + hundreds of unrevoked refresh tokens = no abuse controls.

## 7. Junk artifacts worth flagging
- Directories named after CLI flags: `--version/`, `-c/`, `-m/` (created by malformed commands; often contain copies of secret-bearing `.env`)
- `.bak` / `.backup` / `.backup2` matryoshkas
- Duplicate sibling projects: verify with `diff -r proj proj-new | wc -l` (0 lines diff = exact duplicate)
- Model binaries duplicated (`yolo11n.pt` ×5): `find . -name "*.pt"`
- Frozen experimental forks (`_light2`, `_light3`) — measure divergence before recommending deletion

## 8. Frontend quick sweep (React/TS)
```
grep -rn "localStorage" src/ --include=*.ts*      # token storage location
grep -rn "ws://\|http://" src/ --include=*.ts*    # hardcoded non-TLS endpoints
grep -rc "catch" src/pages/Dashboard.tsx          # zero catch = silent failures
grep -rn "alert(\|confirm(" src/pages/            # native dialogs where toast lib exists
ls src/components/ui/ | wc -l                     # vs how many are actually imported (dead shadcn components)
find src -name "*.backup*" -o -name "*.bak"
```
Three API clients in one repo (`src/api.ts` + `src/api/client.ts` + `src/api/auth.ts`) = consolidation finding.

## Severity shorthand used in reports
CRITICAL = remotely exploitable auth bypass / token forgery · HIGH = secret exposure, privilege escalation · MEDIUM = hygiene (no rate limit, junk with secrets, no migrations/tests).
