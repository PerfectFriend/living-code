# Hardcoded Path Fixes and Systemd Units - Session 2026-08-28

This document summarizes the specific fixes made during the session to address:
- D-02: Hardcoded paths in live node files
- D-04: Missing systemd units for smp/xftp
- D-14: Missing AmbientCapabilities in systemd user units
- D-23: Remaining hardcoded paths in shutdown.sh, monitor, restore-tor-keys.sh

## 1. Hardcoded Path Eradication (Go files)

Replaced all instances of `/home/thomas/` and `/home/tomas/` with PlatformPaths equivalents:

### internal/protocols/builtin.go
- `/home/thomas/bin/v2ray/xray` → `paths.DefaultPlatformPaths().Bin("v2ray/xray")`
- `/home/thomas/bin/hysteria2` → `paths.DefaultPlatformPaths().Bin("hysteria2")`

### internal/bridge/bridge.go
- Hardcoded paths in systemd unit template → `os.UserHomeDir()` with string formatting

### internal/api/paranoidx_handler.go
- `os.Getenv("HOME") + "/.local/share/ParanoidX"` → `paths.DefaultPlatformPaths().DataDir()`

### internal/api/paranoidx_vless.go and internal/api/paranoidx_vmess.go
- `filepath.Join(os.Getenv("HOME"), "ParanoidX", "scripts", "setup-*.sh")` 
  → `filepath.Join(paths.DefaultPlatformPaths().DataDir(), "..", "..", "ParanoidX", "scripts", "setup-*.sh")`

### internal/api/config_testing.go
- `cfgTestXrayBin`, `baseDir`, `rankingPath` → `paths.DefaultPlatformPaths()` equivalents

### internal/cryptocloud/storage.go
- `os.Getenv("HOME") + "/.local/share/ParanoidX/cryptocloud"`
  → `filepath.Join(paths.DefaultPlatformPaths().DataDir(), "cryptocloud")`

### internal/vpnchain/supervisor.go
- `/home/thomas/bin/v2ray/xray`
  → `filepath.Join(paths.DefaultPlatformPaths().Bin(""), "v2ray", "xray")`

## 2. Systemd Units for SMP/XFTP (D-04)

Created two new systemd user units:

### systemd/paranoidx-smp.service
```ini
[Unit]
Description=ParanoidX SMP Server
After=network-online.target tor@default.service
Wants=network-online.target

[Service]
Type=simple
User=%i
Group=%i
Environment=HOME=/home/%i
ExecStart=%h/bin/ParanoidX -smp-server -listen 0.0.0.0:5223
Restart=on-failure
RestartSec=5
StartLimitInterval=60s
StartLimitBurst=3
AmbientCapabilities=CAP_NET_BIND_SERVICE
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
PrivateDevices=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX

[Install]
WantedBy=default.target
```

### systemd/paranoidx-xftp.service
```ini
[Unit]
Description=ParanoidX XFTP Onion File Server
After=network-online.target tor@default.service
Wants=network-online.target

[Service]
Type=simple
User=%i
Group=%i
Environment=HOME=/home/%i
ExecStart=%h/bin/ParanoidX -xftp-server -listen 0.0.0.0:5225
Restart=on-failure
RestartSec=5
StartLimitInterval=60s
StartLimitBurst=3
AmbientCapabilities=CAP_NET_BIND_SERVICE
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
PrivateDevices=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX

[Install]
WantedBy=default.target
```

## 3. Script Fixes (D-23)

### scripts/shutdown.sh
- Replaced hardcoded `/home/thomas/bin/ParanoidX` with `$REAL_HOME/bin/ParanoidX`
- Replaced hardcoded `/home/thomas/.local/share/ParanoidX` with `$REAL_HOME/.local/share/ParanoidX`
- Added logic to determine real user:
  ```bash
  REAL_USER=$(id -un 1000 2>/dev/null || true)
  REAL_HOME=$(getent passwd "$REAL_USER" | cut -d: -f6)
  [[ -z "$REAL_USER" || -z "$REAL_HOME" ]] && { REAL_USER="$USER"; REAL_HOME="$HOME"; }
  ```

### scripts/restore-tor-keys.sh
- Applied same real user determination logic as shutdown.sh
- Used `$REAL_HOME` for all path references

### scripts/startup.sh (in docker/)
- Added real user detection:
  ```bash
  REAL_USER=$(id -un 1000 2>/dev/null || true)
  REAL_HOME=$(getent passwd "$REAL_USER" | cut -d: -f6)
  [[ -z "$REAL_USER" || -z "$REAL_HOME" ]] && { REAL_USER="$USER"; REAL_HOME="$HOME"; }
  ```
- Set dashboard paths using real user:
  - `DASHBOARD_BIN="$REAL_HOME/bin/ParanoidX"`
  - `DASHBOARD_DATA_DIR="$REAL_HOME/.local/share/ParanoidX"`

## 4. Install Script Update (D-25)

Updated `scripts/install.sh` to:
- Use the new systemd units (paranoidx-smp.service, paranoidx-xftp.service)
- Ensure proper user/group substitution in unit files
- Added autostart configuration for monitor and smp/xftp units

## 5. Verification Steps

After applying fixes:
1. `go vet ./internal/...` - Check for unused imports and syntax errors
2. `go build ./cmd/ParanoidX` - Verify binary builds successfully
3. `strings ~/bin/ParanoidX | grep -c chain.json` - Verify VPN chain presence
4. `grep -r '/home/thomas\|/home/tomas' --include='*.go' --include='*.sh' --include='*.service' --include='*.py' . | grep -v '/.git/'` - Should return empty (no hardcoded paths)
5. `systemctl --user daemon-reload && systemctl --user enable paranoidx-smp paranoidx-xftp` - Verify units load correctly
6. `journalctl --user -u paranoidx-smp -f` and `journalctl --user -u paranoidx-xftp -f` - Verify services start without errors

## 6. Key Learnings

- Always use `PlatformPaths` interface for paths that need to vary by user/environment
- Systemd user units should use `%i` for User/Group and `%h` for home directory in ExecStart
- AmbientCapabilities=CAP_NET_BIND_SERVICE is required for binding to privileged ports (<1024) without full root
- Scripts must determine the real user (not assuming $USER or $HOME) when running in systemd context
- The canonical dev copy (XAudit/PXNode) often lags the live node (~//ParanoidX) - always verify which tree you're building from
- Before deploying a newly built binary, verify critical features are present (e.g., chain.json for VPN functionality)

## References

- PlatformPaths interface: `internal/paths/paths.go`
- Systemd unit template: `internal/bridge/bridge.go` (look for systemd unit generation)
- Real user pattern: Used consistently across all fixed scripts