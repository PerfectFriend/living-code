# Tor Hidden Services + SimpleX Bridge Setup

## Overview
This document covers the complete setup for running SimpleX Chat services through Tor hidden services on the PX Node stack.

## Architecture
```
┌─────────────────────────────────────────────────────────────────┐
│                        Tor Container (ParanoidX-tor)            │
│  ┌──────────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────────┐         │
│  │Dashboard │ │ SMP  │ │ XFTP │ │ ICE  │ │ Auditor  │         │
│  │ :80      │ │:5223 │ │:443  │ │:3478 │ │ :80      │         │
│  └────┬─────┘ └──┬───┘ └──┬───┘ └──┬───┘ └────┬─────┘         │
└───────┼───────────┼───────┼───────┼───────┼──────┼────────────┘
        │           │       │       │       │      │
        ▼           ▼       ▼       ▼       ▼      ▼
┌─────────────────────────────────────────────────────────────────┐
│  Docker Network / host.docker.internal                          │
│  ┌──────────────┐ ┌──────────────────┐ ┌────────────────────┐  │
│  │ ParanoidX    │ │ ParanoidX-smp-   │ │ ParanoidX-xftp-    │  │
│  │ Node :8080   │ │ server :5223     │ │ server :443        │  │
│  └──────────────┘ └──────────────────┘ └────────────────────┘  │
│  ┌──────────────────┐                                           │
│  │ ParanoidX-coturn │                                           │
│  │ :3478/:5349      │                                           │
│  └──────────────────┘                                           │
└─────────────────────────────────────────────────────────────────┘
```

## Tor Hidden Service Configuration (`docker/tor/torrc`)

```torrc
# Dashboard (Go server on host via docker gateway)
HiddenServiceDir /var/lib/tor/dashboard
HiddenServicePort 80 host.docker.internal:8080

# SMP (messaging relay)
HiddenServiceDir /var/lib/tor/smp
HiddenServicePort 5223 ParanoidX-smp-server:5223

# XFTP (file & media relay)
HiddenServiceDir /var/lib/tor/xftp
HiddenServicePort 443 ParanoidX-xftp-server:443

# ICE / TURN server
HiddenServiceDir /var/lib/tor/ice
HiddenServicePort 3478 ParanoidX-coturn:3478
HiddenServicePort 5349 ParanoidX-coturn:5349

# Auditor Dashboard (same Go server, /auditor path)
HiddenServiceDir /var/lib/tor/auditor
HiddenServicePort 80 host.docker.internal:8080
```

## Critical Fix: Node Listen Address

**Problem**: Tor container couldn't reach `host.docker.internal:8080` because ParanoidX node was listening on `127.0.0.1:8080` only.

**Fix**: Start node on `0.0.0.0:8080`:
```bash
~/bin/ParanoidX -listen 0.0.0.0:8080 -data ~/.local/share/ParanoidX
```

This allows the Tor container (via Docker's gateway `172.17.0.1`) to reach the node.

## SimpleX Bridge Setup

### 1. Install simplex-chat-island CLI
```bash
mkdir -p ~/bin
curl -L -o ~/bin/simplex-chat-island "https://github.com/simplex-chat/simplex-chat/releases/download/v6.5.2/simplex-chat-ubuntu-24_04-x86_64"
chmod +x ~/bin/simplex-chat-island
~/bin/simplex-chat-island --version  # Verify: SimpleX Chat v6.5.2.0
```

### 2. Initialize Profile with SMP Onion Address
```bash
# Get SMP onion address from Tor hidden service
SMP_ONION=$(cat ~/.local/share/ParanoidX/tor-hs/smp/hostname)
echo "smp://<fingerprint>@${SMP_ONION}:5223" > ~/.local/share/ParanoidX/smp_client_address.txt

# Initialize profile (run once, non-interactive)
echo "Island Services Bot" | ~/bin/simplex-chat-island \
  -d ~/.local/share/ParanoidX/island-bot \
  --socks-proxy 127.0.0.1:9050 \
  -s "smp://<fingerprint>@${SMP_ONION}:5223" \
  -p 5230
```

### 3. Bridge Connection
The Go bridge (`internal/bridge/bridge.go`) connects to the CLI's WebSocket on port 5230. The CLI must be running with `-p 5230` for the bridge to connect.

```bash
# Start CLI as WS gateway (in background)
~/bin/simplex-chat-island \
  -d ~/.local/share/ParanoidX/island-bot \
  --socks-proxy 127.0.0.1:9050 \
  -s "smp://<fingerprint>@${SMP_ONION}:5223" \
  -p 5230 &
```

### 4. Verify Bridge Status
```bash
curl http://127.0.0.1:8080/api/chat/status
# Expected: {"bridge":true,"contacts":0,"messages":0,"reconnect_count":0,"simplex_cmd":true}
```

## Onion Addresses (Generated on First Tor Start)

```bash
# Dashboard
cat ~/.local/share/ParanoidX/tor-hs/dashboard/hostname
# q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion

# SMP
cat ~/.local/share/ParanoidX/tor-hs/smp/hostname
# 7czed3rxeryz4zxlo7wiwgz36yfmdwvu6ylv5wkby3trei3qsuw4lnqd.onion

# XFTP
cat ~/.local/share/ParanoidX/tor-hs/xftp/hostname
# fv3pfzxih5sjf33jmusfbskmd2i3lywaaaysh6tijc7df7k6sijq3yyd.onion

# ICE/TURN
cat ~/.local/share/ParanoidX/tor-hs/ice/hostname
# rigx5uuqk5bgvcikjfbtqenw5qn3fra34nkynrrrfp2sijophhqu4pqd.onion

# Auditor
cat ~/.local/share/ParanoidX/tor-hs/auditor/hostname
# aytiwnc5xwrrqnvxduychtzezfq77omtxbje5elmwmwsaa6zmfidtkid.onion
```

## Testing Hidden Services

```bash
# Dashboard (HTML)
curl --socks5-hostname 127.0.0.1:9050 -s http://<dashboard-onion>.onion --max-time 30

# Auditor (HTML)
curl --socks5-hostname 127.0.0.1:9050 -s http://<auditor-onion>.onion --max-time 30

# SMP (TLS - no HTTP response expected on raw curl)
# XFTP (TLS - no HTTP response expected on raw curl)
# ICE/TURN (TLS/TCP - no HTTP response expected on raw curl)
```

## Monitoring Integration

The node-monitor.py reads bridge status from `/api/chat/status`:
- `bridge: true` = connected (green indicator)
- `bridge: false` = disconnected (yellow/syncing indicator)

Auto-heal triggers after 3 consecutive polls with bridge down.

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Tor can't reach dashboard | Node must listen on `0.0.0.0:8080`, not `127.0.0.1:8080` |
| Bridge shows disconnected | CLI not running with `-p 5230` or profile not initialized |
| SMP onion not reachable | Check `ParanoidX-smp-server` container logs, verify port 5223 |
| Hidden service hostname missing | Tor container needs bind mounts for `/var/lib/tor/<service>` |
| Permission denied on CLI run | Ensure `chmod +x ~/bin/simplex-chat-island` |

## Session Notes (2026-08-20)

- Fixed node-monitor.py indentation bugs in `_poll()` function
- Fixed bridge status source: now reads from `/api/chat/status` instead of `/api/health`
- Updated all `simplex-node` paths to `ParanoidX` in monitor config
- Fixed Docker container names in log poller (ParanoidX-* vs simplex-node-*)
- Tor hidden services all 5 working after node listen address fix
- SimpleX CLI v6.5.2 downloaded and profile initialized
- Bridge now shows `connected` with 0 reconnects
- Monitor tray indicator shows green (healthy)