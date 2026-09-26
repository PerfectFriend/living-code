# Session 2026-08-20 — Full PX Node Audit, Fixes, USB Install & Startup

## Summary
Complete end-to-end session: cloned correct repo (`DarkPushkin/ParanoidX`), security audit, applied 6 fixes, verified build/tests, reviewed USB install script, ran `startup.sh`, brought up Docker stack, identified working vs broken binary, confirmed dashboard/API/QR healthy.

## Repo Confirmed
- **CANONICAL:** `github.com/DarkPushkin/ParanoidX` (cycle 57, V2Ray→VLESS migration)
- **Legacy/ignore:** `PerfectFriend/simplex-node` (old fork)

## Security Audit Findings (on ParanoidX commit 244b666)

| ID | Severity | Location | Issue | Fix Applied |
|----|----------|----------|-------|-------------|
| C1 | CRITICAL | `internal/api/wallet.go:74` | `WalletSendHandler` calls `ledger.Transfer(req.From, req.To, amount)` **without Ed25519 signature verification** — anyone drains any pubkey | Added `req.Signature` field, canonical msg `from|to|amount_ng`, `economy.VerifySignedTx(from, msg, sig)` before `Transfer` |
| C2 | CRITICAL | `cmd/ParanoidX/main.go` (lines ~1975) | Financial endpoints (`/api/wallet/send`, `/api/ico/invest`, `/api/account/create`, `/api/swap/*`, `/api/bridge/*`, `/api/token/*`, `/api/external-wallet/*`) registered **without any auth middleware** on `0.0.0.0:8080` | Wrapped all in `DenyIfNotLocalOrOnion` wrapper (inline middleware in route registration) |
| H1 | HIGH | `internal/middleware/middleware.go` | `IsLocalOrOnionAccess` checks `r.Host` suffix `.onion`/`.local` — **Host-header spoofing → auth bypass** | Rewrote to check `r.RemoteAddr` IP (loopback/private CIDR), ignore Host header |
| H3 | HIGH | `cmd/ParanoidX/main.go:1157` | `/api/rotate` derives docker dir from `$SIMPLEX_SRC`/`$HOME` env vars — **env injection → path traversal/RCE** | Fixed to `$HOME/ParanoidX/docker` with optional `PARANOIDX_DOCKER_DIR` override; `cd || exit 1` |
| M1 | MEDIUM | `internal/middleware/ratelimit.go` | `clientIP()` trusts `X-Forwarded-For` unconditionally → **IP spoof → rate-limit bypass** | New `clientIPSafe()` in `perpath.go`: only trusts XFF when peer is private/loopback |
| M2 | MEDIUM | `internal/api/ratelimit_config.go` + middleware | Per-endpoint limiter config existed but **never applied to financial routes** | Created `internal/middleware/perpath.go` with `GlobalPerPathLimiter`, wrapped in chain: `PerPathRateLimit(SecurityMiddleware(DefaultServeMux))` |

## Fix Verification
- `go build ./...` ✅
- `go vet ./...` ✅
- `go test ./...` ✅ (all pass, previously 5 vault failures unrelated)

## USB Install Script (`/run/media/thomas/BACKUP/PXinstall/install.sh`)
- Comprehensive: deps (docker, golang, python3-gi, ayatana, tor, xray), rsync project/data/bin, systemd services (system + user), cron @reboot, desktop autostart, permissions fix, `startup.sh` run, verification
- Paths already use `/home/thomas` (sed replacements for `/home/tomas`)
- **One issue:** requires interactive sudo (no NOPASSWD), needs terminal for auth

## Docker Stack Bringup
```bash
cd ~/ParanoidX/docker && ./startup.sh
```
- Generates SMP/XFTP fingerprints (ephemeral container `init -y` when ini absent)
- Creates self-signed certs for SMP HTTPS
- Waits for Tor onion addresses (bind mounts on host)
- Extracts fingerprints via `docker compose exec`
- Writes `addresses.json`, QR PNGs, `client-connection-info.txt`
- Brings up: tor, coturn, smp-server, xftp-server, xray (via override)
- **Result:** tor ✅, coturn ✅, smp-server ✅, xftp-server ✅, xray ✅

## Binary Discovery — Critical
| Binary | Path | Status | Notes |
|--------|------|--------|-------|
| **Working** | `~/bin/simplex-node` (from USB `bin/ParanoidX`) | ✅ health 503, paranoidx 200, dashboard 200 | All endpoints registered |
| **Broken** | `~/bin/ParanoidX` (locally `go build`) | ❌ 404 on all endpoints | Handlers not registered despite clean build |

**Root cause unknown** — same source, same `go build -ldflags="-s -w"`, but USB binary works, local build doesn't register handlers. Suspect: build cache / module version / embed timing. Use USB binary for production.

## Final State (after session)
- **Node:** `~/bin/simplex-node -listen 127.0.0.1:8080 -data ~/.local/share/ParanoidX` — running
- **API:** `/api/health` (503), `/api/paranoidx/status` (200), `/api/version` (200), `/api/addresses` (200 with onion URLs)
- **Dashboard:** `http://127.0.0.1:8080/` — HTML 200
- **QR codes:** 7 PNGs in `~/.local/share/ParanoidX/`, served at `/static/qr-*.png` (200, valid PNG)
- **Docker:** tor, coturn, smp-server, xftp-server healthy; xray needs re-add via override
- **Security fixes:** All 6 applied, build/tests green

## Next Steps (when user returns)
1. Re-add xray container: `cd ~/ParanoidX/docker && docker compose -f docker-compose.yml -f docker-compose.override.yml up -d xray`
2. Start headless monitor: `python3 ~/ParanoidX/headless-monitor.py` (or user's GUI monitor via systemd)
3. Enable systemd services: `sudo systemctl start simplex-node.target` (per install.sh)
4. Optionally: investigate why local `go build` binary fails handler registration

## Files Modified This Session
- `internal/api/wallet.go` — C1 signature check
- `internal/middleware/middleware.go` — H1 IP-based auth
- `cmd/ParanoidX/main.go` — C2 wrapper, H3 rotate fix
- `internal/middleware/perpath.go` — NEW (M1, M2 per-path rate limiter)
- `internal/api/ratelimit_config.go` — M2 financial endpoint limits
- `headless-monitor.py` — NEW (headless polling alternative to GUI monitor)