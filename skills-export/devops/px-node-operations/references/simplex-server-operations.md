# SimpleX Server Operations on PX Node (Tor Hidden Services)

Complete runbook for SimpleX messaging (SMP) and file transfer (XFTP) services over Tor, plus troubleshooting patterns discovered on torquemada.

## Versioning (2026-08-26)

- **Current servers**: SMP server v7.0.1.0 / XFTP server v7.0.1.0 (live, release 2026-07-31)
- **Client compatibility**: Android SimpleX v6/v7 fully compatible with v7.0.1.0 — version is NEVER the cause of connectivity issues
- **Upgrades**: https://git.simplex.chat/simplex-chat/simplexmq/releases

## Critical: XFTP Silent Failure — Storage Directory

XFTP server **silently fails** to store/retrieve files if the storage directory (from `file-server.ini`) does not exist on disk. TCP/TLS handshake succeeds, Tor onion is reachable, port listens — but every `receiveFile` call returns `No such file or directory` in logs.

**Diagnosis:**
```bash
# 1. Check port
ss -tlnp | grep 5225
# 2. Check config
grep "^path" /home/thomas/ParanoidX/native/xftp/etc/file-server.ini
# 3. Check if directory exists — MOST COMMON ROOT CAUSE
ls -la <path-from-config>
# 4. Check logs for storage errors
journalctl --user -u paranoidx-xftp -n 20 --no-pager
```

**Fix (use user-writable path, never `/srv/` without sudo):**
```bash
mkdir -p /home/thomas/ParanoidX/native/xftp/files
chmod 700 /home/thomas/ParanoidX/native/xftp/files
# Edit file-server.ini: path = /home/thomas/ParanoidX/native/xftp/files
systemctl --user restart paranoidx-xftp
```

**Symptoms user-side**: client sees XFTP server as reachable but file transfer always fails. SMP works but files don't.

## SimpleX Onboarding — One-Time Link Pattern (v6.x+)

**The #1 confusion for users**: exchanging links in both directions creates TWO contacts — one for each side of the pair. Feels like "broken one-way chat".

**WHY**: Each `simplex:/i#...` link creates ONE bidirectional connection. Two links = two connections. Answers arrive in connection #1, questions go from connection #2. Users think it's "one-way chat".

**Correct protocol** (unbreakable):
1. **ONE side only** generates link: `Connect → Share One-Time Link`
2. **Other side scans QR** (uses app's camera button instantly)
3. **Only ONE chat appears** — dois not exist forever
4. Delete both duplicate chats BEFORE re-onboarding

**The link is strictly one-time**: once scanned, link dies on SMP server permanently. New link = new contact.

**For PX Node**: always run your OWN smp+/xftp server. Keep preset servers off in client settings. Client address strings:
```
smp://<fingerprint>@<smp-onion>:5223
xftp://<fingerprint>@<xftp-onion>:443
```
(We do NOT rotate onion keys without explicit user command — existing clients are zero-touch.)

## Onion Service System Architecture (PX Node Pattern)

**Correct path for every service**: Tor hidden service ONLY. NEVER port-forward a main public IP. NEVER add public ingress. Onion is the only transport.

Example pattern:
```
SMP     → onion → 127.0.0.1:5223 (ParanoidX-smp-server, native systemd)
XFTP    → onion → 127.0.0.1:5225 (ParanoidX-xftp-server, native systemd)
TURN    → onion → 127.0.0.1:3478 (ParanoidX-coturn, Docker)
ICE     → onion → 127.0.0.1:8000 (future voice/video relay)
Dashboard → onion → 127.0.0.1:18000 (pxnode-admin, Go)
```

**COST RULE** (from session 2026-08-26): any new hidden service dir MUST be `chmod 700`. `chmod 775` on even one folder makes the entire Tor service fail config validation, leaving all hidden services permanently dead without giving an error code. Always validate with:
```bash
stat -c "%a %n" ~/.local/share/ParanoidX/tor/hidden_services/*/
# Expected: 700 for every entry
```

## Coturn over Tor (Voice/Video Calls)

**Goal**: TURN relay through Tor onion, NOT direct IP + NAT traversal.

**Config** (`/ParanoidX/docker/coturn/turnserver.conf` for PX Node):
- `listening-port=3478`, `tls-listening-port=5349` on `127.0.0.1` ONLY
- Remove `no-udp` — Tor hidden service forwards TCP but UDP through coturn works differently.
- **No `external-ip`** needed (relay address comes from Tor, not local)
- Fixed user (`user=user:pass`) for SimpleX client string

**Compose** (`docker-compose.yml`):
```yaml
ports:
  - "127.0.0.1:3478:3478/tcp"   # ONLY local, Tor proxies externally
  - "127.0.0.1:5349:5349/tcp"
```
Never map `0.0.0.0:3478` on host — those ports die or conflict.

**Client config** (SimpleX Android):
- Settings → Network & servers → WebRTC ICE servers
- **Configure ICE servers**: ON
- Strings:
  ```
  turn:pxnode:<password>@<turn-onion>:3478?transport=tcp
  turns:pxnode:<password>@<turn-onion>:5349?transport=tcp
  ```
- **Always use relay**: ON — voices work on same Wi-Fi but ALWAYS through TURN for reliability

**What happens if wrong**:
- Port 443 on TURN config + port 443 on Tor host = coturn fails to start with address-already-in-use
- Node monitor stuck in `Created` state: old container lingers, must force-removebefore `compose up`

## Key Commands
```bash
# Hidden service health
systemctl --user status paranoidx-tor-server
ss -tlnp | grep 9050
grep "Bootstrapped 100" ~/.local/share/ParanoidX/logs/tor-server.log

# Get onion addresses
for svc in smp xftp dashboard auditor ice turn; do  cat ~/.local/share/ParanoidX/tor/hidden_services/$svc/hostname; done

# XFTP storage
ls -la /home/thomas/ParanoidX/native/xftp/files  # must exist and be writable
ls -la ~/.local/share/ParanoidX/tor/hidden_services/xftp/  # must exist

# Client bridge status (VPN1→VPN2→Tor→Onion)
ss -tlnp | grep 10815
curl -s --socks5-hostname 127.0.0.1:10815 https://api.ipify.org  # must return NL IP
```
