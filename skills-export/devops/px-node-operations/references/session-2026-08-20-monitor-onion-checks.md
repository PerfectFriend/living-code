# Session 2026-08-20: Node Monitor Onion Health Checks & Tray Icon States

## Summary
Updated the PX Node GUI monitor (`node-monitor.py`) with:
1. **Onion-based health checks** — Every 60s, tests all 5 Tor hidden services via SOCKS5
2. **Dynamic tray icon colors** — Green/Yellow/Red/Blue based on composite health
3. **SimpleX bridge monitoring** — Tracks bridge status via `/api/chat/status`
4. **Auto-heal states** — Bridge down >5min = restart, API down 3x = recovery
5. **Node listen fix** — Changed from `127.0.0.1:8080` → `0.0.0.0:8080` for Docker/Tor access

## Tor Hidden Services (All Operational)
| Service | Onion Address | Port | Protocol |
|---------|--------------|------|----------|
| Dashboard | `q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion` | 80 | HTTP |
| SMP | `7czed3rxeryz4zxlo7wiwgz36yfmdwvu6ylv5wkby3trei3qsuw4lnqd.onion` | 5223 | TLS |
| XFTP | `fv3pfzxih5sjf33jmusfbskmd2i3lywaaaysh6tijc7df7k6sijq3yyd.onion` | 443 | TLS |
| ICE/TURN | `rigx5uuqk5bgvcikjfbtqenw5qn3fra34nkynrrrfp2sijophhqu4pqd.onion` | 3478/5349 | TLS/TCP |
| Auditor | `aytiwnc5xwrrqnvxduychtzezfq77omtxbje5elmwmwsaa6zmfidtkid.onion` | 80 | HTTP |

## Monitor Color States
```python
colors = {
    "healthy": ((0, 180, 80), (0, 220, 100)),      # Green - All OK
    "degraded": ((210, 160, 0), (255, 210, 30)),   # Yellow - Onion services down
    "down": ((200, 40, 40), (250, 70, 70)),        # Red - API unreachable
    "syncing": ((30, 100, 220), (60, 140, 255)),   # Blue - Bridge disconnected
    "recovering": ((210, 160, 0), (255, 210, 30)),  # Yellow - Running recovery scripts
    "unknown": ((120, 120, 120), (170, 170, 170)), # Gray - Initial state
}
```

## Onion Health Check Function
```python
def check_onion_service(onion_addr, port, timeout=15):
    """Test if an onion service is reachable via Tor SOCKS5"""
    import socks
    import socket
    s = socks.socksocket()
    s.set_proxy(socks.SOCKS5, "127.0.0.1", 9050)
    s.settimeout(timeout)
    try:
        s.connect((onion_addr, port))
        s.close()
        return True
    except Exception:
        return False

def check_all_onion_services():
    """Check all ParanoidX onion services"""
    results = {}
    results["dashboard"] = check_onion_service("q273p7co...onion", 80)
    results["smp"] = check_onion_service("7czed3rx...onion", 5223)
    results["xftp"] = check_onion_service("fv3pfzx...onion", 443)
    results["ice"] = check_onion_service("rigx5uuq...onion", 3478)
    results["auditor"] = check_onion_service("aytiwnc5...onion", 80)
    return results
```

## Polling Logic (60s interval)
```python
# Every poll:
# 1. API health + chat status
# 2. If API healthy + bridge connected:
#    - Run onion checks
#    - If any onion service down → health_status = "degraded"
# 3. If bridge down >5min → health_status = "syncing" → auto-restart
# 4. If API down 3 consecutive polls → health_status = "recovering" → run recovery
```

## SimpleX Bridge Setup
```bash
# Download CLI
curl -L -o ~/bin/simplex-chat-island \
  "https://github.com/simplex-chat/simplex-chat/releases/download/v6.5.2/simplex-chat-ubuntu-24_04-x86_64"
chmod +x ~/bin/simplex-chat-island

# Initialize profile with SMP onion
echo "Island Services Bot" | ~/bin/simplex-chat-island \
  -d ~/.local/share/ParanoidX/island-bot \
  --socks-proxy 127.0.0.1:9050 \
  -s smp://xlxM8uqJQZgu45bi2OSDokYilqEP8RGBeBb48f0UvTY=@7czed3rx...onion:5223 \
  -p 5230
```

## Node Listen Address Fix
```bash
# WRONG - Tor container can't reach
~/bin/ParanoidX -listen 127.0.0.1:8080 -data ~/.local/share/ParanoidX

# CORRECT - Accessible via host.docker.internal
~/bin/ParanoidX -listen 0.0.0.0:8080 -data ~/.local/share/ParanoidX
```

## Key Fixes Applied This Session
1. **Indentation fixes** in `_poll()` function (nested function structure)
2. **Bridge status source** — Changed from `/api/health` (no bridge field) → `/api/chat/status`
3. **Fetch JSON** — Treat 404 as error, only accept 503 body for `/api/health`
4. **DATA_DIR paths** — All `simplex-node` → `ParanoidX` references updated
5. **Docker container names** — `simplex-node-*` → `ParanoidX-*` in log collection
6. **PySocks** — Installed system-wide (`/usr/bin/python3 -m pip install PySocks --break-system-packages`)

## Verification Commands
```bash
# Test onion services manually
curl --socks5-hostname 127.0.0.1:9050 -s http://q273p7co...onion --max-time 30

# Check monitor log
tail -f ~/.local/share/ParanoidX/node-monitor.log

# Check chat status
curl http://127.0.0.1:8080/api/chat/status

# Check all APIs
curl http://127.0.0.1:8080/api/health
curl http://127.0.0.1:8080/api/paranoidx/status
```