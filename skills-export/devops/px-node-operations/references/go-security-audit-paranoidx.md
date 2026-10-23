# Go Security Audit — ParanoidX (worked example)

**Proven on:** `github.com/DarkPushkin/ParanoidX` @ `244b666` (Cycle 57), 67k LOC, 41 pkgs, 473 HTTP endpoints, `cmd/ParanoidX/main.go` = 3,525 lines (god object), `internal/api/admin.go` = 4,139 lines (god object).

**Toolchain note:** Go not on PATH by default — `export PATH=$PATH:/usr/local/go/bin` (Go 1.25.0 on this box). `go build ./...` downloads modules on first run.

---

## Build/test baseline (what passed)
- `go build ./...` ✅ (app.html IS embedded — unlike the legacy `PerfectFriend/simplex-node` fork which was missing it and failed clean clone)
- `go vet ./...` ✅
- `go test ./...` ✅ all packages (no FAIL — vault quota bug that broke old fork is FIXED here)
- BIP39 is now PROPER (real 32-byte entropy + PBKDF2 in `internal/crypto/bip39/bip39.go`) — old fork had a non-recoverable stub; that finding is CLOSED.

## Findings (ranked)

### CRITICAL
1. **`/api/wallet/send` — no signature check** (`internal/api/wallet.go:46-93`). `ledger.Transfer(req.From, req.To, req.AmountNg)` runs on trust of `req.From` alone. `economy.VerifySignedTx` exists but is NOT called. → Anyone knowing a victim pubkey can drain it:
   `curl -X POST http://<node>:8080/api/wallet/send -d '{"from":"<victim>","to":"<attacker>","amount_ng":999999999999}'`
2. **Financial endpoints public, no auth** (`cmd/ParanoidX/main.go:1937,1967,1975`). `/api/wallet/send`, `/api/ico/invest`, `/api/account/create`, `/api/account/restore`, `/api/wallet/receive`, `/api/wallet/history`, `/api/swap/*`, `/api/bridge/*` registered WITHOUT `DenyIfNotLocalOrOnion`. Vault/treasury ARE guarded — these are not.

### HIGH
3. **Host-header spoofing → auth bypass** (`internal/middleware/middleware.go:32-47`). `IsLocalOrOnionAccess` checks `strings.HasSuffix(r.Host, ".onion"/".local")`. Client controls Host. `curl -H "Host: x.onion" http://<node>:8080/api/treasury/state` → 200. Fix: validate `r.RemoteAddr` IP, not Host; for onion access use reverse-proxy whitelist.
4. **Hardcoded WebRTC secret** (`internal/webrtc/webrtc.go:99`): `secret = "kgQk2982rPZScVKSI9gIuPOhroefjRgt3rRr1Y1f"` default. Generate per-install, store in `secrets.json` (gitignored).
5. **`/api/rotate` bash RCE-vector** (`cmd/ParanoidX/main.go:1147-1199`): builds sh script from `$HOME`/`$SIMPLEX_SRC` env, runs `bash`. Guarded only by the spoofable middleware. Fix: fixed paths via config; check exit code.

### MEDIUM
6. **Rate limiter trusts `X-Forwarded-For`** (`internal/middleware/ratelimit.go:64`). `clientIP()` returns XFF unconditionally → spoofable, bypasses unlock/brute-force limits.
7. **Per-endpoint limiter not applied to finance** (`internal/api/ratelimit_config.go` creates `GlobalPerEndpointLimiter`, used only by `/api/admin/*`). Wrap wallet/ico/account in `GlobalPerEndpointLimiter.Middleware()`.

## Report template (deliver as MEDIA .md, Russian if user is RU)
- Resume table: build/vet/test status, counts of CRIT/HIGH/MED.
- Per finding: severity, file:line, exploit snippet, fix.
- Positives section (what's already fixed vs the legacy fork).
- Prioritised fix table (id, priority, action, file).
- Verification commands block.

## Recurring vuln class (remember)
Financial endpoints on `0.0.0.0:8080` without auth AND without signature verification is the #1 finding in BOTH the legacy fork and the current ParanoidX. Always check it first in any future audit of this codebase.
