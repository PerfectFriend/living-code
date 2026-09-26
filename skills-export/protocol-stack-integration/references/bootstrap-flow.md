# Bootstrap Flow — First-Run Auto-Config

**When:** First run of `setup-native-xray.sh` on a new host, or when `bootstrap.sh --fresh` is invoked.

**Goal:** Auto-detect hardware/kernel, generate all cryptographic material, create protocol configs, write systemd services, start services, and begin optimization loop.

---

## 1. Detection Phase

### 1.1 Hardware & CPU Features
```bash
# Check for AES-NI
if grep -q 'flags.*aes' /proc/cpuinfo; then
  AES_NI=1
else
  AES_NI=0
  echo "Warning: AES-NI not detected, some cipher operations may be slower"
fi

# Check for SHA-NI
if grep -q 'flags.*sha' /proc/cpuinfo; then
  SHA_NI=1
else
  SHA_NI=0
fi

# Check kernel version for WireGuard
KERNEL_VERSION=$(uname -r | cut -d. -f1-2)
if dpkg -l | grep -q linux-modules; then
  WIREGUARD_KMOD=1
else
  WIREGUARD_KMOD=0
  echo "Note: WireGuard kernel module not packaged; wireguard-go will be used"
fi

# Check for xdp/bpf support
if ls /sys/fs/bpf 2>/dev/null; then
  BPF_SUPPORT=1
else
  BPF_SUPPORT=0
fi

# Check for DCO (OpenVPN data channel offload)
if ls /dev/dco 2>/dev/null; then
  DCO_AVAILABLE=1
  echo "DCO device available — OpenVPN will use kernel fast-path"
else
  DCO_AVAILABLE=0
  echo "No DCO device — OpenVPN will use user-space data path"
fi
```

### 1.2 Kernel Module Loading
```bash
# Load WireGuard if not already loaded
if ! lsmod | grep -q "^wireguard "; then
  modprobe wireguard 2>/dev/null || echo "Warning: could not load wireguard kernel module"
fi

# Load xdp if needed and available
if [ "$BPF_SUPPORT" -eq 1 ] && ! ip xdp show programs attached 2>/dev/null; then
  echo "BPF supported but no XDP programs loaded"
fi
```

---

## 2. Cryptographic Material Generation

### 2.1 X25519 Keys (VLESS Reality)
```bash
# Generate Reality keypair
X25519_OUTPUT=$($XRAY_BIN x25519)
PRIV_KEY=$(echo "$X25519_OUTPUT" | grep "PrivateKey:" | awk '{print $2}')
PUB_KEY=$(echo "$X25519_OUTPUT" | grep "Password (PublicKey):" | awk '{print $3}')
SHORT_ID=$(openssl rand -hex 8)

# Store for registry
echo "X25519 private key: $PRIV_KEY"
echo "X25519 public key: $PUB_KEY"
echo "Reality short ID: $SHORT_ID"
```

### 2.2 WireGuard Key Pair
```bash
WG_PRIV_KEY=$(wg genkey)
WG_PUB_KEY=$(echo "$WG_PRIV_KEY" | wg pubkey)
WG_PRESHARED=$(wg genpsk)

# Store for registry and configs
mkdir -p "$DATA_DIR/wg-keys"
echo "$WG_PRIV_KEY" > "$DATA_DIR/wg-keys/private"
echo "$WG_PUB_KEY" > "$DATA_DIR/wg-keys/public"
echo "$WG_PRESHARED" > "$DATA_DIR/wg-keys/preshared"
```

### 2.3 ECDSA P-384 Certificates (OpenVPN / TLS)
```bash
# Generate CA key
openssl ecparam -genkey -name prime384r1 -out "$DATA_DIR/ca.key" 2>/dev/null
openssl ec -in "$DATA_DIR/ca.key" -outform pem -out "$DATA_DIR/ca.pem" 2>/dev/null

# Generate server key + cert
openssl ecparam -genkey -name prime384r1 -out "$DATA_DIR/server.key" 2>/dev/null
openssl req -new -x509 -key "$DATA_DIR/server.key" \
  -out "$DATA_DIR/server.crt" \
  -days 365 \
  -subj "/CN=paranoidx-server" \
  -addext "subjectAltName=DNS:paranoidx-server,DNS:localhost,IP:127.0.0.1" \
  2>/dev/null

# Generate client key + cert
openssl ecparam -genkey -name prime384r1 -out "$DATA_DIR/client.key" 2>/dev/null
openssl req -new -key "$DATA_DIR/client.key" \
  -out "$DATA_DIR/client.csr" \
  -subj "/CN=paranoidx-client" \
  2>/dev/null

# Sign client cert with server cert as CA
openssl x509 -req -in "$DATA_DIR/client.csr" \
  -CA "$DATA_DIR/server.crt" \
  -CAkey "$DATA_DIR/server.key" \
  -out "$DATA_DIR/client.crt" \
  -days 365 \
  -set_serial 01 \
  2>/dev/null

# Generate TLS-Auth key (HMAC)
openvpn --genkey --secret "$DATA_DIR/ta.key" 2>/dev/null
```

### 2.4 Hysteria2 Self-Signed Cert
```bash
# Hysteria2 uses its own cert generation or standard TLS
openssl ecparam -genkey -name prime256v1 -out "$DATA_DIR/hysteria.key" 2>/dev/null
openssl req -new -key "$DATA_DIR/hysteria.key" \
  -out "$DATA_DIR/hysteria.csr" \
  -subj "/CN=hysteria2.paranoidx.net" \
  2>/dev/null
openssl x509 -req -in "$DATA_DIR/hysteria.csr" \
  -signkey "$DATA_DIR/hysteria.key" \
  -out "$DATA_DIR/hysteria.crt" \
  -days 365 \
  2>/dev/null
```

---

## 3. Protocol Config Generation

### 3.1 Xray Config (all protocols)
See `setup-native-xray.sh` for the full config generation. Key aspects:
- SOCKS inbound on port 10810
- VLESS Reality inbound on port 10813 (with generated PRIV_KEY, PUB_KEY, SHORT_ID)
- VMess inbound on port 10814
- Trojan inbound on port 10815
- Shadowsocks inbound on port 10816
- WireGuard inbound on port 10817 (config generated separately)
- Hysteria2 inbound on port 10818 (config generated separately)

### 3.2 WireGuard Config
Generated as `wg0.conf` in `~/.local/share/ParanoidX/wireguard/`:
```ini
[Interface]
PrivateKey = <WG_PRIV_KEY>
Address = 10.8.0.2/24
DNS = 1.1.1.1

[Peer]
PublicKey = <WG_PUB_KEY>
PresharedKey = <WG_PRESHARED>
Endpoint = 0.0.0.0:10817
AllowedIPs = 0.0.0.0/0, ::/0
PersistentKeepalive = 25
```

### 3.3 OpenVPN Config
Generated as `server.conf` in `~/.local/share/ParanoidX/openvpn/`:
- ECDSA P-384 server cert/key
- TLS 1.3 only
- DCO auto-detection (`/dev/dco` present?)
- `push "redirect-gateway def1"` for default routing
- `push "dhcp-option DNS 1.1.1.1"` for DNS

### 3.4 Hysteria2 Config
Generated as `config.json` in `~/.local/share/ParanoidX/hysteria2/`:
```json
{
  "listen": ":10818",
  "tls": {
    "cert": "./server.crt",
    "key": "./server.key"
  },
  "obfs": {
    "type": "tls",
    "cert": "./obfs.crt",
    "key": "./obfs.key"
  },
  "downlinkCapacity": "500 Mbps",
  "uplinkCapacity": "500 Mbps",
  "auth": {
    "type": "static",
    "static": "hysteria-secret"
  },
  "arch": "amd64",
  "balancing": "random"
}
```

### 3.4 Client Config Files

**VLESS Reality client (JSON):**
```json
{
  "vless": "vless://$UUID@127.0.0.1:$VLESS_PORT?type=tcp&security=reality&pbk=$PUB_KEY&fp=chrome&sni=$SNI&sid=$(echo $SHORT_ID | head -c 8)&flow=xtls-rprx-vision#ParanoidX-VLESS-Reality"
}
```

**VMess client (base64-encoded):**
```json
{
  "vmess": "vmess://$(echo -n '{"v":"2","ps":"ParanoidX-VM","add":"127.0.0.1","port":"'$VMESS_PORT'","id":"'$VMESS_UUID'","aid":"0","scy":"auto","net":"tcp","type":"none","host":"","path":"","tls":"tls","sni":"'$SNI'","alpn":"","fp":"chrome"}' | base64 -w 0)"
}
```

**Trojan client (JSON):**
```json
{
  "trojan": "trojan://$UUID@127.0.0.1:$TROJAN_PORT?security=tls&sni=$SNI&fp=chrome#ParanoidX-Trojan"
}
```

**Shadowsocks client (JSON):**
```json
{
  "shadowsocks": "ss://$(echo -n '2022-blake3-aes-256-gcm:$SS_UUID' | base64 -w 0)@127.0.0.1:$SHADOWSOCKS_PORT#ParanoidX-SS"
}
```

**WireGuard client (peer config segment):**
```ini
[Peer]
PublicKey = $WG_PUB_KEY
PresharedKey = $WG_PRESHARED
Endpoint = 0.0.0.0:10817
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 25
```

**OpenVPN client ( .ovpn ):**
See `setup-openvpn.sh` for the full client config generation.

**Tailscale status:**
```bash
tailscale status
tailscale ip addr
```

---

## 4. Systemd Service Generation

### 4.1 Xray Service
`~/.config/systemd/user/paranoidx-xray.service`:
```ini
[Unit]
Description=ParanoidX Native Xray (All Protocols)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=thomas
Group=thomas
Environment=HOME=/home/thomas
Environment=USER=thomas
WorkingDirectory=$XRAY_DIR
ExecStartPre=/bin/bash -c 'pkill -f "$XRAY_BIN" 2>/dev/null; fuser -k $SOCKS_PORT/tcp $VLESS_PORT/tcp $VMESS_PORT/tcp $TROJAN_PORT/tcp $SHADOWSOCKS_PORT/tcp $WIREGUARD_PORT/udp 2>/dev/null; exit 0'
ExecStart=$XRAY_BIN run -c $XRAY_DIR/config.json
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
KillMode=control-group
TimeoutStopSec=30

# Hardening
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
MemoryDenyWriteExecute=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
SystemCallFilter=@system-service
CapabilityBoundingSet=CAP_NET_BIND_SERVICE CAP_NET_ADMIN

[Install]
WantedBy=default.target
```

### 4.2 WireGuard Service
`~/.config/systemd/user/paranoidx-wireguard.service`:
```ini
[Unit]
Description=ParanoidX WireGuard
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=thomas
Group=thomas
Environment=HOME=/home/thomas
Environment=USER=thomas
WorkingDirectory=$WG_DIR

ExecStartPre=/bin/bash -c '
  if ! lsmod | grep -q "^wireguard "; then
    modprobe wireguard
  fi
  if [ -f /dev/dco ]; then
    echo "DCO available"
  fi
'

ExecStart=wg-quick up wg0
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
```

### 4.3 OpenVPN Service
`~/.config/systemd/user/paranoidx-openvpn.service`:
```ini
[Unit]
Description=ParanoidX OpenVPN with DCO
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=thomas
Group=thomas
Environment=HOME=/home/thomas
Environment=USER=thomas
WorkingDirectory=$OPENVPN_DIR

# DCO auto-detection
ExecStartPre=/bin/bash -c '
  if ls /dev/dco 2>/dev/null; then
    echo "DCO device available, enabling DCO mode"
    sed -i "s|^#dco|dco|" server.conf
    sed -i "s|^#dco-version|dco-version|" server.conf
  else
    echo "No DCO device, using standard mode"
  fi
'

ExecStart=openvpn --config $OPENVPN_DIR/server.conf
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
KillMode=process
TimeoutStopSec=30

# Hardening
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
MemoryDenyWriteExecute=yes

[Install]
WantedBy=default.target
```

### 4.4 Hysteria2 Service
`~/.config/systemd/user/paranoidx-hysteria2.service`:
```ini
[Unit]
Description=ParanoidX Hysteria2 (QUIC)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=thomas
Group=thomas
Environment=HOME=/home/thomas
Environment=USER=thomas
WorkingDirectory=$HYSTERIA_DIR

ExecStart=$HYSTERIA_BIN server -c config.json
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
KillMode=control-group
TimeoutStopSec=30

[Install]
WantedBy=default.target
```

### 4.5 Tailscale Service
`~/.config/systemd/user/paranoidx-tailscaled.service`:
```ini
[Unit]
Description=ParanoidX Tailscale Daemon
After=network-online.target
Wants=network-online.target

[Service]
Type=forking
User=thomas
Group=thomas
Environment=HOME=/home/thomas
Environment=USER=thomas

ExecStartPre=/bin/bash -c '
  if ! command -v tailscaled >/dev/null 2>&1; then
    curl -fsSL https://tailscale.com/install.sh | sh 2>/dev/null || apt-get update && apt-get install -y tailscale 2>/dev/null
  fi
'

ExecStart=tailscaled --state=$TAILSCALE_DIR/tailscaled.state --socks5-server="127.0.0.1:10810" --advertise-routes="10.8.0.0/24" --hostname="paranoidx-$HOSTNAME" &
sleep 5

tailscale up --auth-key "$(cat $TAILSCALE_DIR/AUTHKEY 2>/dev/null || echo PLACEHOLDER)" --hostname="paranoidx-$HOSTNAME" --accept-routes --advertise-tags="tag:paranoidx" --ssh

Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
KillMode=process
TimeoutStopSec=30

[Install]
WantedBy=default.target
```

---

## 5. Optimization Loop Initialization

### 5.1 Start the Optimizer
After bootstrap completes, the optimizer loop begins:

```bash
# Run once initially to populate registry
bash /home/thomas/ParanoidX/scripts/optimizer.sh

# Then set up recurring (via cron or systemd timer)
# /etc/systemd/system/paranoidx-optimizer.timer
# /etc/systemd/system/paranoidx-optimizer.service
```

### 5.2 Cron-based recurring (alternative to systemd timer):
```cron
# /etc/cron.d/paranoidx-optimizer
# Run optimizer every 5 minutes
*/5 * * * * thomas /home/thomas/ParanoidX/scripts/optimizer.sh >> /home/thomas/.local/share/ParanoidX/logs/optimizer.log 2>&1
```

### 5.3 Optimization loop (optimizer.sh internal):
```bash
# Pseudo-code for the optimization cycle:
while true; do
  # 1. Fetch active configs (limit 20)
  CONFIGRESULTS=$(sqlite3 "$REGISTRY_DB" "SELECT config_hash, protocol, config_json FROM config_registry WHERE is_active = 1 ORDER BY success_rate DESC LIMIT 20;")
  
  # 2. Test each config in parallel (max 10)
  for each config in CONFIGRESULTS; do
    test_config "$config" &  # background each test
    wait_for_parallel --max 10
  done
  
  # 3. Update registry with test results
  # ... SQL UPDATE for each config's success_rate, avg_latency_ms, bandwidth_mbps, test_count, last_tested
  
  # 4. Re-rank and promote/demote/archive
  # ... SQL UPDATE is_active based on thresholds
  
  # 5. Restart services with new PRIMARY configs
  systemctl --user restart paranoidx-xray.service
  
  # 6. Wait for next cycle (5 min)
  sleep 300
done
```

---

## 6. Verification Checklist (Bootstrap Complete)

- [ ] All detection phase variables set (AES_NI, SHA_NI, WIREGUARD_KMOD, BPF_SUPPORT, DCO_AVAILABLE)
- [ ] X25519 keys generated (PRIV_KEY, PUB_KEY, SHORT_ID)
- [ ] WireGuard key pair generated and stored in `~/.local/share/ParanoidX/wg-keys/`
- [ ] ECDSA P-384 certs generated (CA, server, client; ta.key)
- [ ] Hysteria2 cert generated
- [ ] Xray config generated with all inbounds (ports 10810-10818)
- [ ] WireGuard wg0.conf generated in `~/.local/share/ParanoidX/wireguard/`
- [ ] OpenVPN server.conf generated in `~/.local/share/ParanoidX/openvpn/`
- [ ] Hysteria2 config.json generated in `~/.local/share/ParanoidX/hysteria2/`
- [ ] Client config files generated (VLESS JSON, VMess base64, Trojan JSON, SS JSON, WG peer, OpenVPN .ovpn)
- [ ] systemd user services created for all protocols:
  - `paranoidx-xray.service` ✅
  - `paranoidx-wireguard.service` ✅
  - `paranoidx-openvpn.service` ✅
  - `paranoidx-hysteria2.service` ✅
  - `paranoidx-tailscaled.service` ✅
- [ ] All services enabled: `systemctl --user enable paranoidx-*.service`
- [ ] Health endpoints responsive:
  - `curl --socks5 127.0.0.1:10810 http://ipinfo.io/ip` (SOCKS proxy)
  - `curl 127.0.0.1:10813` (VLESS Reality response)
  - `curl 127.0.0.1:10814` (VMess response)
- [ ] Optimizer ran at least once: `bash /home/thomas/ParanoidX/scripts/optimizer.sh`
- [ ] Registry populated: `sqlite3 ~/.local/share/ParanoidX/Configs.db "SELECT COUNT(*) FROM config_registry;"` returns > 0
- [ ] No error output during any phase

---

## 7. Post-Bootstrap

After bootstrap completes, the system is self-maintaining:

1. **Optimizer runs every 5 minutes** (cron/systemd timer) — continuously tests, re-ranks, and promotes/demotes configs
2. **Subscriptions auto-update every 60 minutes** (if enabled) — fetches new configs from GitHub, parses, tests, adds to registry
3. **Manual config import** — place `.json`/`.conf`/`.ovpn` files in their respective dirs; optimizer auto-detects and adds to registry
4. **Health monitoring** — tray indicator shows color status (green=healthy, yellow=degraded, red=down, blue=syncing, gray=unknown)
5. **Config registry** — persistent SQLite database at `~/.local/share/ParanoidX/Configs.db` survives reboots; all new configs are tracked with scoring and lifecycle

**Never manually edit:** config_json fields in the registry — the optimizer manages these. For manual changes, use `bootstrap.sh --fresh` to regenerate, or add new configs via subscription import.