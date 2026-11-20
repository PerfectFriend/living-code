---
name: systemd-autostart-management
description: Use when changing Linux boot autostart and desktop icons.
version: 1.0.0
author: Hermes Agent
---

# Linux boot autostart & service management (this host)

## When to Use
- Asked to remove apps/services from autostart, stop them now, keep manual launch from the desktop, or report freed system resources.

## Procedure

1. Inventory what actually starts each app before touching anything:
   - system units: `systemctl list-unit-files --all | grep -iE '<name>'` plus wants dirs: `find /etc/systemd/system -name '*.wants' -type d -exec ls {} \;`
   - user units: `systemctl --user list-unit-files --all | grep -iE '<name>'`
   - other users: `loginctl show-user <u>` (Linger) and `<home>/.config/systemd/user/*.wants/`
   - XDG autostart: `~/.config/autostart/`, `/etc/xdg/autostart/`
   - boot-time scripts: read ExecStart of oneshot/restore units — they can nohup-start processes and run `docker compose up` with no enabled unit at all
   - containers: `docker ps -a` — script-started stacks are invisible to systemctl
2. Disable + stop, system first, one approval-gated command at a time:
   - `sudo systemctl disable --now <units...>`
   - `systemctl --user disable --now <units...>`
   - lingering other-user session: `loginctl disable-linger <user>` + `sudo systemctl stop user@<UID>.service`
   - project containers only: `sudo docker stop <names>` — never touch unrelated projects' containers
3. Kill orphans: units with KillMode=process leave child daemons after stop. Check with bracket patterns, then kill: `pgrep -af '[n]exxusd'`, `pkill -f '[n]exxusd.*store\.redb'`
4. Keep desktop launch working: launchers are `~/Desktop/*.desktop` (they never autostart — only ~/.config/autostart entries and systemd wants do). Verify every binary path in Exec with `ls -la`; fix stale paths in place. For root-owned stacks add a wrapper script and a .desktop with `Exec=pkexec /home/<user>/bin/<script>.sh` (script: `systemctl start <target>` + `docker compose up -d` where needed).
5. Verify, then report resources: for every touched unit check `is-enabled` + `is-active`; `ps -u <svc-user>` must be empty; `pgrep -af` clean; `docker ps` shows only unrelated containers. Resource report: `free -h`, `swapon --show`, `df -h /`, `uptime`, `ps aux --sort=-%mem | head`.

## Pitfalls

- A post-reboot/restore oneshot unit re-launches processes at boot (nohup, docker compose) even when the real services are disabled — disable that unit too, or the app returns after reboot.
- `pkill -f <pattern>` matches your own `sh -c` command line and kills your own shell (SIGTERM) — always bracket one char: `pkill -f '[n]exxusd'`.
- `linger=yes` on a system user keeps a full session (dbus/pipewire) at boot even with zero enabled user units — `loginctl disable-linger` + `stop user@UID` frees it.
- Approval-gated commands (sudo, service stop) sent in a parallel batch can all time out if the user is away — send them one at a time and wait; for read-only discovery use non-sudo commands so no approval is needed.
- `find / -xdev` skips other mounts — scan each mount from `df -h` separately.
- Desktop icons and autostart are separate mechanisms: disabling a unit never removes ~/Desktop icons; a .desktop in ~/.config/autostart is the XDG autostart and survives `systemctl disable`.
- Rust binaries live under per-project cargo-target dirs (`~/build/cache/cargo-target-<project>/release`); an Exec pointing at the shared `cargo-target/release` is stale — fix to the per-project path and verify the file exists.
- Programmatically generated units must escape every interpolated value: control chars (incl. `\n`) → reject with an error, never write the unit; `\`/`"` escaped, `%`→`%%`, `$`→`$$`; all paths quoted; env var names whitelisted. Otherwise a config value containing a newline writes its own directives (e.g. `ExecStartPre=`) into the unit. Emit `NoNewPrivileges=yes`, `PrivateTmp=yes`, `TimeoutStopSec`, `StartLimitIntervalSec/Burst` by default, and never hardcode a build-host `/home/<user>/...` path — resolve binary/store via env overrides (`NEXXUSD_BIN`, `NEXXUS_STORE`, ...) so the generated unit is machine-independent. Code-level recipe: skill `tauri-desktop-daemon-supervisor`, `references/unit-file-generation.md`.

## Host map

references/host-service-map.md lists the concrete units per app on this machine (NeXXuS, PXNode/ParanoidX, lemonade, W420). Verify against live systemctl before acting — the map is a starting point, not truth.
