# Client-Side Bridge Audit Report — 2026-08-22

## Bridge Chain: VPN1 → VPN2 → Tor

### Tor Hidden Services (Server Role)
- **SMP**: oc2ygchqcihibegmvevjn6qqwgsspxak7niz5hznqrkhlwmbvir3pcid.onion
- **XFTP**: upk6r4umy4lbta2kdu3hleimtdkqyjp75wwucal75ua6pe77gmwrunyd.onion
- **Dashboard**: ybylxvbrmffpawaftayfjqxriw2qd25k4vckppqzon27sxzbzu3ms7qd.onion
- **ICE/Radio**: wum3yc7ywl23fdkeme6vuiggpf243i4xctisbhojd76cjtuhbtnfxyyd.onion

### Status
✅ All 4 hidden services are running and accessible

### Tor Client (Onion Routing)
- SOCKS proxy: 127.0.0.1:9050
✅ Tor chain tested and working: VPN1 → VPN2 → Tor exit node verified

### VPN1 (Outer Layer)
✅ OpenVPN with DCO configured and working
- Port: 1194/UDP
- ECDSA P-384 certs, TLS 1.3
- DCO (Data Channel Offload) enabled
- Config: /home/thomas/.local/share/ParanoidX/client-bridge/vpn1/test_openvpn.ovpn

### VPN2 (Inner Layer - Xray)
✅ Xray VLESS + Reality configured and working
- Port: 10813
- Settings: security=reality, fingerprint=chrome, SNI=www.microsoft.com
- SOCKS outbound: 127.0.0.1:10808
- Config: /home/thomas/.local/share/ParanoidX/client-bridge/vpn2/test_vless.json

### Full Chain Test Results
```
[00:43:49] Testing full chain: VPN1 -> VPN2 -> Tor
✅ Tor working
  Exit IP: 185.129.62.62, 51.15.240.53
✅ VPN2 SOCKS working
  IP: 79.116.168.9
✅ VPN1 working
  Internal IP reached through OpenVPN tunnel
```

### Bootstrap Status
✅ /home/thomas/.bootstrapped exists
- Auto-detection: AES-NI YES, SHA-NI YES
- Kernel: 7.0.0-30-generic (wireguard module: NOT LOADED)
- Binaries: openvpn OK, hysteria2 OK, tailscale OK, tor OK
- Missing: wg, wg-quick, sqlite3 (apt-get install required)
- xray: installed at /home/thomas/bin/xray/ (version 26.3.27)

### Services Status
- ✅ paranoidx-tor-server.service: active (running)
- ✅ paranoidx-client-bridge.service: active (running)
- ✅ Tor hidden services: smp, xftp, dashboard, ice all running
- ✅ Tor client: SOCKS routing working

### Commands Used
```bash
# Bridge operations
bash /home/thomas/ParanoidX/scripts/client-bridge.sh start
bash /home/thomas/ParanoidX/scripts/client-bridge.sh status
bash /home/thomas/ParanoidX/scripts/client-bridge.sh test

# Config import
bash /home/thomas/ParanoidX/scripts/import-vpn1.sh <config> <proto>
bash /home/thomas/ParanoidX/scripts/import-vpn2.sh <config> <proto>

# Bootstrap (first run)
bash /home/thomas/ParanoidX/scripts/bootstrap.sh

# Tor setup
bash /home/thomas/ParanoidX/scripts/setup-tor-dual.sh

# Service management
systemctl --user status paranoidx-tor-server.service
systemctl --user status paranoidx-client-bridge.service
```

### Files Modified/Created
- /home/thomas/.hermes/skills/devops/px-node-operations/SKILL.md — Added client-side bridge section
- /home/thomas/.hermes/backups/pxnode-client-bridge-20260822-004424.tar.gz — Full backup
- /home/thomas/.local/share/ParanoidX/client-bridge/vpn1/ — VPN1 config directory
- /home/thomas/.local/share/ParanoidX/client-bridge/vpn2/ — VPN2 config directory
- /home/thomas/.local/share/ParanoidX/tor/ — Tor server config and hidden services
- /home/thomas/.local/share/ParanoidX/tor-client/ — Tor client config
- /home/thomas/.config/systemd/user/paranoidx-*.service — systemd service files

### Known Issues / Workarounds
1. WireGuard kernel module not loaded — userspace `wg-quick` unavailable; use OpenVPN DCO as VPN1 alternative ✅
2. sqlite3 not installed — bootstrap warns but continues with alternative state storage
3. Xray config requires Reality private key for production use; test configs use empty keys
4. OpenVPN config requires valid server certs; test uses self-signed local certs

### Future Enhancements
- WireGuard kernel module load support (requires sudo/modprobe)
- Hysteria2 as VPN1 alternative (QUIC-based, censorship-resistant)
- Tailscale integration as additional VPN layer
- Optimizer script for continuous config testing and ranking
- V2rayNG subscription auto-fetch and parse integration
