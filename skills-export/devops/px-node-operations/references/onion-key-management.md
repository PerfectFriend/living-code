# Onion Key Management for PXNode Client Bridge

## Overview
The PXNode client bridge uses Tor hidden services for inbound connectivity (SMP, XFTP, Dashboard, ICE, Auditor). Clients have hardcoded onion addresses, so these keys **must persist across restarts** and cannot be regenerated without a secure rotation protocol.

## Architecture

### Key Storage Locations
```
/home/thomas/.local/share/ParanoidX/tor/
├── tor-keys-backup/          ← CANONICAL BACKUP (original keys from Aug 20 14:50)
│   ├── smp/
│   │   ├── hs_ed25519_secret_key
│   │   ├── hs_ed25519_public_key
│   │   └── hostname          ← 7czed3rxeryz4zxlo7wiwgz36yfmdwvu6ylv5wkby3trei3qsuw4lnqd.onion
│   ├── xftp/
│   │   └── hostname          ← fv3pfzxih5sjf33jmusfbskmd2i3lywaaaysh6tijc7df7k6sijq3yyd.onion
│   ├── ice/
│   │   └── hostname          ← rigx5uuqk5bgvcikjfbtqenw5qn3fra34nkynrrrfp2sijophhqu4pqd.onion
│   ├── dashboard/
│   │   └── hostname          ← q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion
│   └── auditor/
│       └── hostname          ← aytiwnc5xwrrqnvxduychtzezfq77omtxbje5elmwmwsaa6zmfidtkid.onion
│
└── hidden_services/          ← ACTIVE KEYS (used by tor-server)
    ├── smp/
    ├── xftp/
    ├── ice/
    ├── dashboard/
    └── auditor/
```

### Client Address Files (Must Match Restored Keys)
| File | Onion Address |
|------|---------------|
| `smp_client_address.txt` | `smp://...@7czed3rxeryz4zxlo7wiwgz36yfmdwvu6ylv5wkby3trei3qsuw4lnqd.onion:5223` |
| `xftp_client_address.txt` | `xftp://...@fv3pfzxih5sjf33jmusfbskmd2i3lywaaaysh6tijc7df7k6sijq3yyd.onion:443` |
| `dashboard_onion.txt` | `q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion` |
| `ice_onion.txt` | `rigx5uuqk5bgvcikjfbtqenw5qn3fra34nkynrrrfp2sijophhqu4pqd.onion` |
| `auditor_onion.txt` | `aytiwnc5xwrrqnvxduychtzezfq77omtxbje5elmwmwsaa6zmfidtkid.onion` |

## Key Management Scripts

### `restore-onion-keys.sh` — Auto-Restore at Boot
```bash
# Location: /home/thomas/ParanoidX/scripts/restore-onion-keys.sh
# Called by: paranoidx-restore-onion-keys.service (Before=paranoidx-tor-server.service)
# Also called by: setup-tor-dual.sh, bootstrap.sh

BACKUP_DIR="/home/thomas/.local/share/ParanoidX/tor-keys-backup"
TARGET_DIR="/home/thomas/.local/share/ParanoidX/tor/hidden_services"
SERVICES="smp xftp ice dashboard auditor"

for svc in $SERVICES; do
    cp -f "$BACKUP_DIR/$svc"/* "$TARGET_DIR/$svc"/
done
```

### `backup-onion-keys.sh` — Manual Rotation Backup
```bash
# Location: /home/thomas/ParanoidX/scripts/backup-onion-keys.sh
# Use ONLY when intentionally rotating keys (after Phase 3 protocol is ready)

SOURCE_DIR="/home/thomas/.local/share/ParanoidX/tor/hidden_services"
BACKUP_DIR="/home/thomas/.local/share/ParanoidX/tor-keys-backup"

for svc in smp xftp ice dashboard auditor; do
    cp -f "$SOURCE_DIR/$svc"/* "$BACKUP_DIR/$svc"/
done
```

### Systemd Service: `paranoidx-restore-onion-keys.service`
```ini
[Unit]
Description=ParanoidX Restore Onion Keys
Before=paranoidx-tor-server.service
After=network-online.target

[Service]
Type=oneshot
ExecStart=/home/thomas/ParanoidX/scripts/restore-onion-keys.sh
RemainAfterExit=yes
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=paranoidx-tor-server.service
```

## Bootstrap Integration

Both `bootstrap.sh` and `setup-tor-dual.sh` now call `restore-onion-keys.sh` after creating torrc-server and before starting tor-server:

```bash
# In bootstrap.sh and setup-tor-dual.sh:
log "=== Tor Dual Setup Complete ==="
log "Restoring original onion keys..."
bash /home/thomas/ParanoidX/scripts/restore-onion-keys.sh
```

## Restored Onion Addresses (Current Production)

| Service | Onion Address | Port | Client Config |
|---------|---------------|------|---------------|
| SMP | `7czed3rxeryz4zxlo7wiwgz36yfmdwvu6ylv5wkby3trei3qsuw4lnqd.onion` | 5223 | `smp_client_address.txt` |
| XFTP | `fv3pfzxih5sjf33jmusfbskmd2i3lywaaaysh6tijc7df7k6sijq3yyd.onion` | 443 | `xftp_client_address.txt` |
| Dashboard | `q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion` | 8000 | `dashboard_onion.txt` |
| ICE/Radio | `rigx5uuqk5bgvcikjfbtqenw5qn3fra34nkynrrrfp2sijophhqu4pqd.onion` | 8000 | `ice_onion.txt` |
| Auditor | `aytiwnc5xwrrqnvxduychtzezfq77omtxbje5elmwmwsaa6zmfidtkid.onion` | — | `auditor_onion.txt` |

## Onion Address Rotation Protocol (Future — Phase 3)

### Problem
Clients have hardcoded onion addresses. Cannot rotate keys without breaking connectivity.

### Solution Design
```
1. ROTATION TRIGGER → Scheduled / Security incident / Manual
2. KEY GENERATION → New ed25519 keys per service
3. SECURE DISTRIBUTION → Sign with node identity key, distribute via:
   - SimpleX Chat (existing channel)
   - Signed JSON over HTTPS (dashboard API)
   - QR codes on dashboard
   - Encrypted email/Telegram (fallback)
4. CLIENT UPDATE → Verify signature → Update config → Test → Confirm
5. GRACE PERIOD → Keep old keys 30 days → Monitor → Decommission
```

## Quick Reference Commands

```bash
# Manual restore
bash /home/thomas/ParanoidX/scripts/restore-onion-keys.sh

# Manual backup (only when rotating intentionally)
bash /home/thomas/ParanoidX/scripts/backup-onion-keys.sh

# Restart tor-server with restored keys
systemctl --user restart paranoidx-tor-server.service

# Verify all onion addresses
for svc in smp xftp ice dashboard auditor; do
  cat /home/thomas/.local/share/ParanoidX/tor/hidden_services/$svc/hostname
done

# Check restore service status
systemctl --user status paranoidx-restore-onion-keys.service

# Enable/disable auto-restore
systemctl --user enable/disable paranoidx-restore-onion-keys.service
```

## Troubleshooting

### Tor Hidden Services Not Generating
```bash
# Check if keys exist
ls -la /home/thomas/.local/share/ParanoidX/tor/hidden_services/*/hostname

# Check tor-server logs
journalctl --user -u paranoidx-tor-server.service -n 50

# Manual restore and restart
bash /home/thomas/ParanoidX/scripts/restore-onion-keys.sh
systemctl --user restart paranoidx-tor-server.service
```

### Client Connection Failing
```bash
# Verify client address files match restored keys
cat /home/thomas/.local/share/ParanoidX/tor/smp_client_address.txt
cat /home/thomas/.local/share/ParanoidX/tor/xftp_client_address.txt

# Verify against hidden_services
cat /home/thomas/.local/share/ParanoidX/tor/hidden_services/smp/hostname
cat /home/thomas/.local/share/ParanoidX/tor/hidden_services/xftp/hostname
```

### New Bootstrap Not Restoring Keys
```bash
# Check bootstrap.sh calls restore-onion-keys.sh
grep restore-onion-keys.sh /home/thomas/ParanoidX/scripts/bootstrap.sh
grep restore-onion-keys.sh /home/thomas/ParanoidX/scripts/setup-tor-dual.sh
```