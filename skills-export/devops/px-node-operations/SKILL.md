---
name: px-node-operations
description: Operate PX Node stack — Go, Python, React, Docker.
trigger: Working on PX Node / SuperGuard / Isle / Royal stack.
---

# PX Node / Royal ParanoidX Transport Node Operations

## Stack Overview
- **Go backend** — API server on `:8080`, SimpleX bridge, Tor, V2Ray/VLESS, economy, wallet
  - **CANONICAL repo: `github.com/DarkPushkin/ParanoidX`** (entry `cmd/ParanoidX/main.go`, ~67k LOC, 41 pkgs, 473 HTTP endpoints)
  - **LEGACY/stale: `PerfectFriend/simplex-node`** (`cmd/simplex-node/main.go`) — older fork, do NOT audit/iterate on it unless user explicitly says so. If you cloned the wrong one the user will say "не тот, это старый" — re-clone from DarkPushkin/ParanoidX.
  - **PITFALL (workflow):** before any heavy clone/audit/build task, CONFIRM the exact repo URL with the user. Do not assume the repo from memory — there are multiple forks (simplex-node, simplex-royal-node, simplex-powernode, ParanoidX). A wrong clone wastes the whole audit pass.
- **Python tray monitor** (`superguard_monitor.py`) — AyatanaAppIndicator3, pystray, manages API/Dashboard/Bot processes
- **React dashboard** (`web-dashboard/`) — Vite + TypeScript + Tailwind, i18n (EN/RU/ES), WebSocket real-time
- **Docker compose** (`docker/`) — smp-server, xftp, coturn, v2ray, tor, MediaMTX
- **Flutter apps** (`apps/isle_app/`, `apps/royal_app/`) — Isle, Royal, Life Elements
- **SQLite stores** — tokens, external wallets, chat, economy

## Key Files
| File | Purpose |
|------|---------|
| `cmd/ParanoidX/main.go` | Entry point, 473 routes, store init (CANONICAL repo) |
| `cmd/simplex-node/main.go` | OLD entry point (legacy PerfectFriend fork — do not edit) |
| `superguard_monitor.py` | Tray monitor, process management |
| `web-dashboard/src/App.tsx` | Main dashboard (all pages) |
| `web-dashboard/src/api.ts` | API client + WebSocket |
| `web-dashboard/src/i18n.ts` | Translations (EN/RU/ES) |
| `docker/docker-compose.yml` | Service stack |

## Monitor Development (pystray + AyatanaAppIndicator3)

## Client-Side Bridge Stack (VPN1 → VPN2 → Tor)

### Overview
The client-side bridge implements a chained topology where the PXNode operates as a **client node**, routing traffic through two VPN layers before entering the Tor network. This design maximizes privacy and obfuscation while maintaining connectivity to all inbound hidden services.

### Architecture
```
VPN1 (Outer Layer)  ──────►  VPN2 (Inner Layer)  ──────►  Tor (Final Hop)
  │                       │                       │
  │                       ▼                       ▼
  │                    WireGuard / OpenVPN     Xray (VLESS/VMess/Trojan/SS)
  │                       │                       │
  ▼                       ▼                       ▼
 10.8.0.0/24 (WG)      127.0.0.1:10808 (SOCKS)     .onion hidden services
```

### Supported Protocols (Client-Side)

| Layer | Protocol | Port | Config Method |
|-------|----------|------|---------------|
| VPN1 | WireGuard | 10817 | `wg-quick up <config>` |
| VPN1 | OpenVPN with DCO | 1194 | `openvpn --config <config>` |
| VPN1 | Hysteria2 | 10818 | `hysteria2 client -c <config>` |
| VPN2 | VLESS + Reality | 10813 | Xray inbound |
| VMess | 10814 | Xray inbound |
| Trojan | 10815 | Xray inbound |
| Shadowsocks | 10816 | Xray inbound |

### Bridge Configuration Files

#### `client-bridge.sh` — Main Orchestrator
```bash
# Start the full chain
bash /home/thomas/ParanoidX/scripts/client-bridge.sh start

# Status check
bash /home/thomas/ParanoidX/scripts/client-bridge.sh status

# Test end-to-end connectivity
bash /home/thomas/ParanoidX/scripts/client-bridge.sh test

# Stop the chain
bash /home/thomas/ParanoidX/scripts/client-bridge.sh stop

# Add VPN1 config (OpenVPN or WireGuard)
bash /home/thomas/ParanoidX/scripts/client-bridge.sh add-vpn1 <config> <proto>

# Add VPN2 config (Xray JSON config)
bash /home/thomas/ParanoidX/scripts/client-bridge.sh add-vpn2 <config> <proto>
```

#### `bootstrap.sh` — First-Run Auto-Setup
```bash
# Auto-detect hardware, kernel, available binaries
# Generate keys and certs
# Fetch subscriptions from GitHub (V2rayNG format URLs)
# Test all imported configs
# Select best configs automatically
# Create systemd services
# Start Tor (server + client)
# Start the VPN1→VPN2→Tor bridge

# Run: bash /home/thomas/ParanoidX/scripts/bootstrap.sh
```

### Scripts Reference
| Script | Purpose |
|--------|---------|
| `scripts/setup-tor-dual.sh` | Tor server + client dual role |
| `scripts/bootstrap.sh` | First-run auto-setup |
| `scripts/client-bridge.sh` | Bridge orchestrator |
| `scripts/import-vpn1.sh` | VPN1 config importer |
| `scripts/import-vpn2.sh` | VPN2 config importer |

### Quick Start

```bash
# First run (auto everything)
bash /home/thomas/ParanoidX/scripts/bootstrap.sh

# Or manual setup:
# 1. Tor dual role
bash /home/thomas/ParanoidX/scripts/setup-tor-dual.sh

# 2. Import VPN1 config
bash /home/thomas/ParanoidX/scripts/import-vpn1.sh /path/to/config.conf openvpn

# 3. Import VPN2 config
bash /home/thomas/ParanoidX/scripts/import-vpn2.sh vless://uuid@host:port?... vless

# 4. Start bridge
bash /home/thomas/ParanoidX/scripts/client-bridge.sh start

# 5. Verify
bash /home/thomas/ParanoidX/scripts/client-bridge.sh test
```

### Troubleshooting

#### VPN1 Not Starting
```
Check: wg-quick or openvpn availability
      config file syntax (openvpn --config --test-crypto)
      TUN/TAP device permissions
```

#### VPN2 Not Starting
```
Check: Xray binary availability
      JSON config syntax
      Port conflicts (10813, 10814, 10815, 10816 must be free)
```

#### Tor Hidden Services Not Generating
```
Check: torrc-server config path
      hidden_services directory permissions
      HiddenServicePort mappings
      Onion addresses in /home/thomas/.local/share/ParanoidX/tor/hidden_services/*/hostname
```

#### Full Chain Failing
```
1. Verify Tor is running: systemctl --user status paranoidx-tor-server.service
2. Verify VPN1: bash /home/thomas/ParanoidX/scripts/client-bridge.sh status
3. Verify VPN2: bash /home/thomas/ParanoidX/scripts/client-bridge.sh status
4. Test each hop independently:
   - torsocks curl https://check.torproject.org
   - openvpn --config <config> --test-crypto
   - xray -test or xray validate config
```

### Integration with SuperGuard Monitor
The client-bridge.sh status can be called from the SuperGuard monitor to display bridge health in the dashboard. See `references/superguard-integration-patterns.md` for the API integration pattern.

### Supported Operations
- ✅ Tor hidden services (SMP, XFTP, Dashboard, ICE)
- ✅ VPN1→VPN2→Tor chain test and verification
- ✅ Config import from V2rayNG subscription format
- ✅ Auto-bootstrap on first run
- ✅ Systemd service management
- ✅ Continuous optimizer loop (future: optimizer.sh)

### Related References
- `references/xray-config-updater.md` — XRay Config Updater details
- `references/gui-monitor-tray-fix.md` — GUI monitor tray fixes
- `references/superguard-integration-patterns.md` — Dashboard integration
- `references/superguard-integration-tests.md` — Integration test patterns


### Critical Requirements
- **Must use system python3** (`/usr/bin/python3`) — venv lacks `gi` module for AyatanaAppIndicator3
- **Install**: `sudo apt-get install python3-gi gir1.2-ayatanaappindicator3-0.1 python3-tk`
- **pystray backend** auto-selects AyatanaAppIndicator3 on Linux with indicator support

### Common Pitfalls & Fixes

#### 1. MenuItem.enabled is Read-Only in AyatanaAppIndicator3
```python
# WRONG — doesn't work with Ayatana backend
item = pystray.MenuItem("Label", action, enabled=lambda: condition)

# CORRECT — recreate entire menu on state change
def _update_menu_state(self):
    status = self.manager.get_status()
    self.tray.menu = self._create_menu(status)  # Full rebuild
```

#### 2. Encoding Errors (latin-1 vs UTF-8)
```python
# WRONG — basicConfig uses latin-1 on some systems
logging.basicConfig(level=logging.INFO, format="...")

# CORRECT — explicit UTF-8 handlers
def setup_logging():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(logging.Formatter(...))
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(logging.Formatter(...))
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    root_logger.setLevel(logging.INFO)
```

#### 3. Process Detection Logic
Classify by exact command patterns:
```python
def get_superguard_pids() -> Dict[str, int]:
    result = subprocess.run(['pgrep', '-af', 'python'], capture_output=True, text=True)
    for line in result.stdout.strip().split('\n'):
        if 'superguard.main' in line: pids['bot'] = int(parts[0])
        elif 'uvicorn app.main:app' in line: pids['api'] = int(parts[0])
        elif 'vite' in line or 'npm' in line: pids['dashboard'] = int(parts[0])
    return pids
```

#### 4. ROCm PyTorch Crashes on AMD 780M
```bash
# Force CPU-only for SuperGuard bot
CUDA_VISIBLE_DEVICES="" ROCR_VISIBLE_DEVICES="" HIP_VISIBLE_DEVICES="" python -m superguard.main
# In code: os.environ.update({"CUDA_VISIBLE_DEVICES": "", "ROCR_VISIBLE_DEVICES": "", "HIP_VISIBLE_DEVICES": ""})
```

#### 5. triton.language AttributeError
```bash
# Reinstall triton CPU-only
pip uninstall -y triton && pip install --no-deps triton --index-url https://download.pytorch.org/whl/cpu
```

## Dashboard Development (React + Vite + TypeScript)

### CSS Variables (Required for Theming)
Define all in `:root` in `App.css`:
```css
:root {
  --bg-primary: #0d1117;
  --bg-secondary: #161b22;
  --bg-tertiary: #21262d;
  --border: #30363d;
  --text-primary: #e6edf3;
  --text-secondary: #8b949e;
  --blue: #58a6ff;
  --green: #3fb950;
  --red: #f85149;
  --orange: #d29922;
  --purple: #a371f7;
  /* ... all component colors */
}
[data-theme="light"] { /* light overrides */ }
```

### API Client Pattern (`api.ts`)
```typescript
// Auto-refresh on 401
if (res.status === 401) {
  const refresh = getRefreshToken();
  const refreshRes = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refresh })
  });
  if (refreshRes.ok) {
    const tokens = await refreshRes.json();
    setTokens(tokens.access_token, tokens.refresh_token);
    // Retry original request with new token
  }
}
clearTokens(); window.location.reload();
```

### WebSocket Client (`api.ts`)
```typescript
class WebSocketClient {
  connect(): Promise<void> { /* token auth, auto-reconnect */ }
  on(type: string, handler: Function) { /* subscribe */ }
  off(type: string, handler: Function) { /* unsubscribe */ }
  isConnected(): boolean
}
export const wsClient = new WebSocketClient();
```

### i18n Structure (`i18n.ts`)
```typescript
type Locale = 'en' | 'ru' | 'es';
export const translations: Record<Locale, Record<string, string>> = { ... };
export function t(locale: Locale, key: string): string { ... }
```

### Page Components — All Follow Same Pattern
```typescript
function PageName({ push, confirm, locale }) {
  const { data, loading, error, refetch } = useApi(() => api.list(siteId), [siteId]);
  const handleDelete = (item) => confirm(msg, () => api.delete(id).then(refetch));
  const handleTest = (item) => api.test(id).then(refetch);
  // Render table/grid with action buttons
}
```

### Stream Viewer (HLS.js)
```typescript
// Dynamic import for HLS.js
const Hls = (await import('hls.js')).default;
if (Hls.isSupported()) {
  const hls = new Hls({ enableWorker: true, lowLatencyMode: true });
  hls.loadSource(hlsUrl);
  hls.attachMedia(videoRef.current);
}
```

## API Endpoints (All Under `/api/v1`)
| Resource | Endpoints |
|----------|-----------|
| Auth | `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me` |
| Sites | `GET/POST /sites`, `GET/PATCH/DELETE /sites/:id`, `GET /sites/:id/dashboard` |
| Cameras | `GET/POST /sites/:siteId/cameras`, `PATCH/DELETE /sites/:siteId/cameras/:id`, `POST /test`, `POST /bindings`, `PATCH /zone` |
| Detectors | `GET/POST /sites/:siteId/detectors`, `PATCH/DELETE /sites/:siteId/detectors/:id`, `POST /test` |
| Actuators | `GET/POST /sites/:siteId/actuators`, `PATCH/DELETE /sites/:siteId/actuators/:id`, `POST /command`, `POST /test` |
| Alarms | `GET /sites/:siteId/alarms`, `POST /ack`, `POST /silence`, `GET /media` |
| Notifiers | `GET/POST /sites/:siteId/notifiers`, `DELETE /sites/:siteId/notifiers/:id`, `POST /test` |
| System | `GET /system/health`, `GET /system/version`, `GET /system/logs`, `POST /system/backup`, `POST /system/restore`, `POST /system/ping`, `POST /system/scan-mac` |
| WebSocket | `WS /api/v1/ws?token=` — real-time alarm events |

## Dashboard Features Checklist (100% Complete)
- [x] Sites CRUD + dashboard view
- [x] Cameras CRUD + test + HLS stream viewer + zone config
- [x] Detectors CRUD + test + toggle enable
- [x] Actuators CRUD + ON/OFF commands + test + toggle
- [x] Alarms list + acknowledge + silence + filter (all/unack/ack)
- [x] Notifiers CRUD + test
- [x] System health/version/logs + backup
- [x] WebSocket real-time alarms + browser notifications + sound
- [x] Light/Dark theme + localStorage persistence
- [x] JWT auth + auto-refresh + persist on reload
- [x] i18n: English, Russian, Spanish

## Session Lessons (2026-08-26)

**Signals this session:**
1. **User corrected the SimpleX chat-onboarding mental model**. One one-time link = ONE connection, not one chat. Two links = two separate dual-way connections. User thought PX Node was broken. **Post-fix lesson in `references/simplex-server-operations.md`** — the #1 onboarding confusion to explain when users report "can't call in both directions".
2. **User directed to make Services work, not just audit**. XFTP went from "seems reachable" to broken because the storage path didn't exist. Pattern: ALWAYS verify the storage directory before declaring a service "done". Default `path = /srv/xftp` (from docs) failed on Unraid because /srv/ wasn't writable. **Post-fix lesson in `references/simplex-server-operations.md`** — storage dir is a silent failure gate.

3. **Tor hidden service restarts were interrupted by container name conflicts** (`ParanoidX-coturn Created` state, not `Up`). Per session workarounds: force-remove old container (`docker rm -f ParanoidX-coturn`) before `docker compose up -d`, or stuck in "Created" state forever. Documented in `references/tor-hidden-services-patterns.md`.

4. **Voice calls via Tor need a correct TURN config**. The shipping `turnserver.conf` had `no-udp` but Tor HiddenServicePort handles TCP only, so this is fine. The confusion was about which ports to map and whether to expose on public IP (never — always onion-only). Vitally, coturn must be reachable ONLY on localhost (127.0.0.1:3478) via Tor. Documented in `references/simplex-server-operations.md`.

## Docker Service Patterns — Per-Service Containers, Systemd Native

PX Node services uses **two different approaches**:
- **Native systemd** (user mode): smp-server, xftp-server (faster startup, easier permissions, binary in `native/`)
- **Docker** (ParanoidX-coturn, ParanoidX-tor): explicitly placed in docker when needed for isolation or specific deps (e.g. coturn comes pre-built in image)

NEVER move XFTP/SMP into Docker without need. Native systemd units:
- `/home/thomas/.config/systemd/user/paranoidx-smp.service` (smp :5223)
- `/home/thomas/.config/systemd/user/paranoidx-xftp.service` (xftp :5225 and :443)
- `/home/thomas/.config/systemd/user/ParanoidX.service` (main API :18000)

These persist across reboots and restart on crash.

## Go Binary Deployment Rule

**Building ParanoidX binary for deployment**:
- ALWAYS work with `/home/thomas/ParanoidX` as the live source
- Never build from `/home/thomas/XAudit/PXNode` — this is a AUDIT copy, divergent from live (may miss `vpnchain/` or `audit/` modules)
- Pattern: copy `cmd/`+`internal/` to `/tmp/livebuild`, apply patches, compile from scratch
- Validate `.so` files with `strings binary | grep -c chain.json` to confirm vpnchain is present (expected: 2+ occurrences)

**Version**: `px-node-C41-C60` (incremental development, 20 cycles). Build string lives in `cmd/ParanoidX/main.go` near route registration.

## Verification Command (copied from session)

```bash
# SMP interactive test via onion
timeout 30 python3 -c "
import socks,ssl
s=socks.socksocket()
s.set_proxy(socks.SOCKS5,'127.0.0.1',9050,rdns=True)
s.settimeout(25)
s.connect(('[smp-onion]',5223))
print('SMP TCP OK')
"

# XFTP test (check logs for errors)
journalctl --user -u paranoidx-xftp -n 20 --no-pager
# Anything about 'No such file or directory' = storage dir missing, fix path
```

## Service Health States

| Component | Healthy signal | Failure signal |
|-----------|---------------|----------------|
| Tor SOCKS | LISTEN 127.0.0.1:9050 + Bootstrap 100% | LISTEN only, or missing |
| Hidden service `hostname` file | Exists, size > 0 | Missing (directory not 700) |
| SMP | port 5223 LISTEN | systemd service inactive |
| XFTP | port 5225 LISTEN | file-server-store.log shows `receiveFile error: ...No such file or directory` |
| Coturn | LISTEN 127.0.0.1:3478 + 5349 | Container in `Created` state (broken config or name conflict) |

## Onboarding Strings for SimpleX (copy-paste ready)

After ALL services are running, user adds servers in SimpleX Android:

**Settings → Network & servers → SMP & XFTP servers (delete all preset, add yours):**
```
smp://[NEW_SMP_ONION]:5223
xftp://[NEW_XFTP_ONION]:443
```

**Settings → Network & servers → WebRTC ICE servers:**
```
turn:pxnode:ParanoidX-TURN-2026@[TURN_ONION]:3478?transport=tcp
turns:pxnode:ParanoidX-TURN-2026@[TURN_ONION]:5349?transport=tcp
```

**Settings → Audio and video calls:**
- Always use relay: ON (required; FLOSS ONION-relay will leak IP if OFF)

QR codes are major helper — add this to the Web UI dashboard under `/webrtc-servers`.

## Verification Commands
```bash
# Health check
curl http://localhost:8080/api/v1/system/health

# Full API test (with auth)
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login -H "Content-Type: application/json" -d '{"email":"test@superguard.com","password":"testpass123"}' | jq -r .access_token)
curl -H "Authorization: Bearer ***" http://localhost:8080/api/v1/sites

# Dashboard
curl http://localhost:5173

# Monitor log
tail -f ~/.config/superguard-monitor/monitor.log
```

## Security Audit Workflow (Go backend)

When the user asks for an audit / "глубокий аудит кода" of the PX/ParanoidX Go backend, run this sequence (proven on `DarkPushkin/ParanoidX`, cycle 57):

1. **Build sanity** — `export PATH=$PATH:/usr/local/go/bin && go build ./...` then `go vet ./...` then `go test ./...`. Report any FAIL (e.g. missing `//go:embed app.html` breaks clean clone; vault quota logic bugs break tests).
2. **Auth surface** — `grep -rn "http.HandleFunc(\"/api" cmd/ParanoidX/main.go`, then for each financial endpoint confirm it is wrapped in `middleware.DenyIfNotLocalOrOnion` OR a real `requireAuth`/X-API-Key. Flag any `/api/wallet/*`, `/api/ico/*`, `/api/account/*`, `/api/swap/*`, `/api/bridge/*` registered WITHOUT a guard.
3. **Signature enforcement** — `WalletSendHandler` must verify Ed25519 sig (`economy.VerifySignedTx`) before `ledger.Transfer`. A send that trusts `req.From` alone = CRITICAL (anyone can drain any pubkey).
4. **Host-header spoofing** — `IsLocalOrOnionAccess` in `internal/middleware/middleware.go` checks `r.Host` suffix `.onion`/`.local`. This is client-controlled → auth bypass. Must check `r.RemoteAddr` IP, not Host.
5. **Hardcoded secrets** — `grep -rniE "secret\s*=\s*\"[A-Za-z0-9]{20,}\""` (found WebRTC default secret in `internal/webrtc/webrtc.go`).
6. **Command execution** — `/api/rotate` (and similar) builds a bash script from env paths and runs it; protected only by the spoofable middleware. Flag as RCE-vector.
7. **SQL** — confirm parameterized queries (`?` placeholders), not `fmt.Sprintf` into SQL.
8. **Rate limiter trust** — `clientIP()` reads `X-Forwarded-For` unconditionally → spoofable; and per-endpoint limiter often exists but is NOT applied to financial routes.

**Recurring vuln class in this codebase:** financial endpoints (`/api/wallet/send`, `/api/ico/invest`, `/api/account/create`) are registered on `0.0.0.0:8080` without auth AND without signature checks. Treat as the #1 audit finding every time.

Full worked example (findings + report template): `references/go-security-audit-paranoidx.md`.

## VLESS/REALITY daemon rules (always-on)

- `kill -HUP xray` TERMINATES xray — xray has no config-reload signal. Never use HUP on an xray process as a "reload"; restart the process instead.
- To make systemd restart a unit's process with a fresh config from outside: SIGKILL it. SIGHUP/SIGINT/SIGTERM/SIGPIPE are CLEAN exits, so `Restart=on-failure` will NOT come back after a TERM; SIGKILL is unclean and restarts.
- Judge prod behavior by the DEPLOYED artifact (`strings <binary> | grep ...`), not by the work-repo source — on this stack they diverge (deployed fixed, work-repo stale).
- Prod VLESS pair gate: 5× `curl --socks5-hostname 127.0.0.1:10810 --connect-timeout 30 --max-time 40 https://www.cloudflare.com/cdn-cgi/trace` → 5/5 `http=200`.

Depth: rotate-handler anatomy, supervisor/watchdog design, real JSON paths for patching xray configs, cross-user signal limits, isolated test recipe → `references/vless-rotate-and-watchdogs.md`.

## References
- `references/reality-vless-handshake-triage.md` — REALITY/VLESS handshake triage: 8192-byte dest cert limit (Xray #6356), `shortIds` in client config, 5s startup-probe delay, prod client-without-server topology ✨ NEW
- `references/vless-rotate-and-watchdogs.md` — VLESS/REALITY rotate & daemon supervision: SIGHUP terminates xray, SIGKILL-vs-SIGTERM for Restart=on-failure, no user-bus inside the node service, supervisor wrapper + watchdog design, real JSON paths for config patching, isolated verification recipe ✨ NEW
- `references/simplex-server-operations.md` — SimpleX server ops: XFTP storage path silent failure, onboarding one-time-link pattern, coturn-over-Tor TURN config ✨ NEW
- `references/tor-hidden-services-patterns.md` — Tor hidden services rules: 700 permissions (silent kill), port mapping patterns, no onion-key rotation, canonical-vs-live copy trap ✨ NEW
- `references/native-go-transport-stack.md` — Native Go Transport Stack: pion/turn/v3 TURN, Tor control port, SimpleX .deb deployment, systemd units, health checks, secret rotation ✨ NEW
- `references/docker-free-dashboard-deployment.md` — Dashboard + API local deployment without Docker (React serve + uvicorn) ✨ NEW
- `references/invisible-onboarding-fields-pattern.md` — Three invisible input fields mapped to background image (no labels, borders, backgrounds) ✨ NEW
- `references/auth-flow-username-invite.md` — Auth: username/password login + invite-only registration ✨ NEW
- `references/monitor-debugging.md` — Session debugging transcript
- `references/dashboard-css-recovery.md` — CSS variable restoration
- `references/actuators-advanced-pattern.md` — Actuators page: state machine, MAC search, auto-poll, real-time sync
- `references/api-endpoint-map.md` — Complete endpoint reference
- `references/superguard-integration-tests.md` — Camera monitoring + alarms + Telegram bot integration tests
- `references/superguard-integration-patterns.md` — Integration patterns, verified API endpoints, test commands, and pipeline verification ✨ NEW
- `references/xray-config-updater.md` — XRay Config Updater: daily cron, GitHub/local V2Ray subscription sources, TCP connectivity test, top-3 server selection, native + Docker config update, xray restart
- `references/gui-monitor-tray-fix.md` — GUI monitor tray fix: system python3 shebang for AyatanaAppIndicator3
- `references/vpn-config-discovery-testing.md` — VPN Config Discovery & Testing: GitHub subscription sources, decoding/parsing, latency testing, top config selection, Cloudflare IP patterns
- `references/branding-auth-dashboard-fixes-2026-08-23.md` — Complete rebranding simplex-node/Royal→PXNode, auth route ordering fix, login/register rewrite, dashboard static file serving fix, full invite→register→login→dashboard flow