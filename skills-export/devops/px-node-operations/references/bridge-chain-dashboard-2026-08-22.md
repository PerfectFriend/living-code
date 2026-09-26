# Bridge Chain Dashboard & API - Session 2026-08-22

## Summary
Complete rebuild of PXNode client-side bridge dashboard with full API coverage.

## What Was Built

### 1. Onion Key Management System
- **Problem**: Tor hidden service keys were regenerated on every restart, breaking client connectivity (clients have hardcoded onion addresses)
- **Solution**: Restored original keys from `/home/thomas/.local/share/ParanoidX/tor-keys-backup/` (dated Aug 20 14:50)
- **Scripts Created**:
  - `scripts/restore-onion-keys.sh` — Restores 5 hidden services (SMP, XFTP, Dashboard, ICE, Auditor)
  - `scripts/backup-onion-keys.sh` — Manual backup for intentional rotation
  - `paranoidx-restore-onion-keys.service` — systemd service running before tor-server at boot
- **Integration**: Called by `setup-tor-dual.sh` and `bootstrap.sh`

### 2. Bridge Chain Architecture (VPN1 → VPN2 → Tor)
| Layer | Protocol | Port | Implementation |
|-------|----------|------|----------------|
| VPN1 (Outer) | OpenVPN DCO | 1194 | ECDSA P-384, TLS 1.3 |
| VPN2 (Inner) | Xray (VLESS/VMess/Trojan/SS/Hysteria2/WG) | 10808 (SOCKS) | Runs over VPN1 interface |
| Tor (Final) | Client (on-demand) + Server (5 HS) | 9050/9051 | Client uses VPN2 SOCKS as upstream |

### 3. Dashboard (43KB SPA, 3 Main Tabs + 5 Config Sub-tabs)

#### Tab 1: Monitor (`📊`)
- Real-time system metrics (CPU/RAM/Disk/Network)
- Bridge chain visualization with status dots
- Onion service checks (5 services, auto/on-demand)
- Docker container management (status, restart)
- SimpleX bridge test + QR
- Live logs with filtering (All/Service/Request/Error/Warning/Debug)

#### Tab 2: Bridge (`🔗`)
- Full chain control (start/stop/restart)
- Per-layer controls (VPN1/VPN2/Tor individual start/stop/restart)
- Connectivity tests with latency measurements
- Quality history charts (sparklines)

#### Tab 3: Config (`⚙`) — 5 Sub-tabs
| Sub-tab | Features |
|---------|----------|
| VPN1 | Drag-drop .conf/.ovpn/.json, URL import, WireGuard/OpenVPN/Hysteria2 |
| VPN2 | Drag-drop .json, URL import (vmess://, vless://, trojan://, ss://, hy2://, wg://) |
| Tor | Hidden services view, key backup/restore/rotate (rotation requires protocol) |
| Auto | Subscription URLs, watch directory, scan interval, fetch subscriptions |
| System | API listen, data dir, log level, poll interval, wipe/reset/restart |

### 4. API Endpoints (27 Total)

#### Bridge Chain
- `GET /api/bridge/status` — Current VPN1/VPN2/Tor status
- `GET /api/bridge/chain` — Chain connectivity (vpn1→vpn2, vpn2→tor, full)
- `POST /api/bridge/start` / `stop` / `start-vpn1` / `stop-vpn1` / `start-vpn2` / `stop-vpn2`

#### Config Management
- `GET /api/config/list?vpn=1|2|auto` — List configs
- `POST /api/config/upload` — Multipart file upload (type + proto)
- `POST /api/config/use` — Set active config
- `POST /api/config/delete` — Delete config
- `POST /api/config/import-url` — Import from vmess:///vless:///trojan:///ss:///hy2:///wg://
- `GET/POST /api/config/system` — System config
- `POST /api/config/auto` — Auto-discovery settings
- `POST /api/config/scan` — Trigger scan
- `POST /api/config/fetch-subs` — Fetch subscriptions

#### Onion Services
- `GET /api/onion/check?onion=...&port=...` — Check single onion
- `POST /api/tor/backup-keys` / `restore-keys` — Key management
- `GET/POST /api/tor/test-client` — Test Tor client

#### System
- `POST /api/admin/restart` — Restart node
- `POST /api/config/wipe` — Wipe all configs
- `POST /api/config/reset` — Reset to defaults

### 5. Go Handler Fixes

#### Empty Body Handling
```go
// Allow empty body for POST endpoints
if err := json.NewDecoder(r.Body).Decode(&req); err != nil && err != io.EOF {
    http.Error(w, "Invalid JSON", 400)
    return
}
if req == nil { req = make(map[string]any) }  // or struct with defaults
```

#### GET + POST Support
- `/api/config/system` — Both GET (read) and POST (write)
- `/api/tor/test-client` — Both GET and POST (dashboard compatibility)

#### Proper Error Handling
- Remove stray `// Defaults for empty body` comments that caused syntax errors
- Remove incorrect `req.Interval` checks from handlers without that field
- Ensure `saveAutoConfig` accepts 3 parameters (watchDir, subscriptions, interval)

### 6. Dashboard Serving
- `dashboard.go` serves `/` and `/api/dashboard` from filesystem (`~/.local/share/ParanoidX/dashboard.html`)
- Falls back to 404 if file missing (no embedded fallback)

## Files Modified/Created

### New Scripts
- `/home/thomas/ParanoidX/scripts/restore-onion-keys.sh`
- `/home/thomas/ParanoidX/scripts/backup-onion-keys.sh`
- `/home/thomas/.config/systemd/user/paranoidx-restore-onion-keys.service`

### Modified Go Files
- `internal/api/api.go` — 27 route registrations
- `internal/api/bridge_chain.go` — All handlers
- `internal/api/dashboard.go` — Filesystem serving

### Dashboard
- `docker/dashboard.html` — 43KB comprehensive SPA

## Verification
All 27 API endpoints tested and working:
- 12 GET endpoints ✅
- 15 POST endpoints ✅
- Dashboard serving correctly ✅
- All 5 onion services restored and accessible ✅
- Bridge chain operational (VPN1→VPN2→Tor) ✅

## Key Commands for Future Sessions

```bash
# Build
cd /home/thomas/ParanoidX && go build -ldflags="-s -w" -o /home/thomas/bin/ParanoidX ./cmd/ParanoidX

# Run
/home/thomas/bin/ParanoidX

# Test API
curl http://127.0.0.1:8080/api/health
curl http://127.0.0.1:8080/api/bridge/chain
curl -X POST http://127.0.0.1:8080/api/bridge/start

# Restore onion keys manually
bash /home/thomas/ParanoidX/scripts/restore-onion-keys.sh

# View logs
tail -f /tmp/paranoidx.log
```

## Next Evolution Steps
1. Implement secure onion address rotation protocol (signed distribution via SimpleX/Telegram/Email)
2. Add P2P layer: IPFS (kubo), Briar, Jami, Bisq/Haveno over Tor
3. WireGuard kernel module installation for VPN1
4. Subscription auto-fetch with real GitHub URLs
5. Optimizer loop for config scoring and failover
6. Flutter Isle app integration (VPN status + wallet + P2P)