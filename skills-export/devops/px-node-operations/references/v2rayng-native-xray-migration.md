# V2rayNG Native Xray Architecture & Migration Plan

## V2rayNG Architecture (from 2dust/v2rayNG - 61k★, Kotlin)

V2rayNG runs **Xray core natively in-process** via `libv2ray` JNI wrapper — **no Docker needed**.

### Core Components
- `CoreNativeManager` — initializes native env, loads `libv2ray.so`
- `CoreServiceManager` — lifecycle (start/stop/reload), VPN/TUN management
- `CoreOutboundBuilder` — converts profiles → outbound configs (VMess/VLESS/Shadowsocks/Trojan/WireGuard/Hysteria2/SOCKS/HTTP)
- `LauncherManager` — starts appropriate service (Root/VPN/Proxy mode)

### Key Insight
**V2rayNG runs Xray core natively in-process (via `libv2ray` JNI), no Docker needed.**

---

## Current Conflict Analysis

| Component | Port | Conflict |
|-----------|------|----------|
| Docker xray | 10808-10813 | ✅ Works |
| Native VLESS | 10813 | ❌ Conflicts with Docker xray |
| Native VMess | 10812 | ❌ Conflicts with Docker xray |

**Root cause**: Two separate Xray instances trying to use overlapping ports:
- Docker xray: ports 10808-10813 (mapping `127.0.0.1:10808-10813->10808-10813/tcp`)
- Native VLESS: port 10813 (from `setup-vless.sh`)
- Native VMess: port 10812 (from `setup-vmess.sh`, deprecated per Xray warning)

---

## Migration Plan: Native Xray Only (V2rayNG Style)

### 1. Remove Docker xray Service
```yaml
# docker-compose.yml - REMOVE xray service entirely
# Keep only: tor, smp-server, xftp-server, coturn
```

### 2. Update Native Xray Config (`setup-vless.sh`)
Handle all protocols in single native Xray config:
```json
{
  "inbounds": [
    {"port": 10810, "protocol": "socks", "tag": "socks-in"},
    {"port": 10813, "protocol": "vless", "settings": {...}, "streamSettings": {...}},
    {"port": 10814, "protocol": "vmess", "settings": {...}},  // VMess on new port
    {"port": 10815, "protocol": "trojan", "settings": {...}}
  ],
  "outbounds": [{"protocol": "freedom"}]
}
```

### 3. Update Monitor (`node-monitor.py`)
- Single native Xray process management
- Ports: 10810 (SOCKS), 10813 (VLESS), 10814 (VMess), 10815 (Trojan)
- Auto-restart single native Xray process

### 4. Update Ports
- VMess: 10812 → **10814** (free)
- VLESS: 10813 ✅ (native)
- SOCKS: 10810 ✅

### 5. Clean Up
- Remove `setup-vmess.sh` (VMess deprecated per Xray warning)
- Remove `paranoidx_vmess.go` / `paranoidx_vless.go` 
- Single `paranoidx_xray.go` for all protocols

---

## Result
Clean V2rayNG-style stack: **single native Xray process, no Docker, no port conflicts, all protocols supported.**