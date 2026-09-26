# VMess Port Conflict — Docker xray vs Native Xray

**Problem:** VMess inbound port (default 10812) conflicts with Docker xray container ports (10808-10813).

**Root cause:** Two separate Xray instances binding to overlapping port ranges:
- Native VMess config: `port: 10812`
- Docker xray service: `127.0.0.1:10808-10813 -> 10808-10813/tcp`

**Symptoms:** 
- VMess fails to start with "address already in use"
- Docker xray logs show bind errors on port 10812
- Monitor shows VLESS/yello indicator but VMess unavailable

**Resolution:**

1. **Change VMess port** from 10812 to 10814 (or higher):
   - Update `internal/api/paranoidx_vmess.go`: `const vmessPort = 10814`
   - Update `scripts/setup-vmess.sh`: `VMESS_PORT=10814`
   - Update all client config references

2. **Remove Docker xray entirely** (recommended):
   - Edit `docker/docker-compose.yml`: remove `xray-server` service
   - Run `docker compose down` then `docker compose up -d`
   - All protocols now handled by single native Xray process

3. **Single native Xray config** (after removal):
   - All protocols in one config file
   - Ports: SOCKS 10810, VLESS 10813, VMess 10814, Trojan 10815, SS 10816, WireGuard 10817, Hysteria2 10818
   - No port overlap possible

**Verification:**
- `systemctl --user restart paranoidx-xray.service`
- `curl 127.0.0.1:10814` → VMess response
- `docker compose ps` → no xray container running
- Monitor: green indicator (all protocols healthy)

**Migration script** (run after docker compose down):
```bash
# Update VMess port in all configs
sed -i 's/10812/10814/g' ~/.local/share/ParanoidX/xray/client*.json
sed -i 's/10812/10814/g' ~/.local/share/ParanoidX/xray/config.json

# Restart native Xray
systemctl --user restart paranoidx-xray.service
```

**Never return to:** Docker xray + native VMess on 10812 simultaneously. Choose one approach:
- Option A: Docker xray only (remove native configs)
- Option B: Native Xray only (remove Docker service, see above)