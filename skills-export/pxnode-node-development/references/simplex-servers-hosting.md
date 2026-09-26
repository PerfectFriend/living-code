# PXNode — Self-hosting SimpleX SMP / XFTP servers

PXNode runs NATIVE SMP + XFTP relays (not the docker images) for the
SimpleX network. Binaries live in `~/ParanoidX/bin` (`smp-server`,
`xftp-server`); configs in `~/ParanoidX/native/{smp,xftp}/etc`; unit files
`paranoidx-smp.service` / `paranoidx-xftp.service` (systemd user).

## Version reality (2026-08-26)
- Our binaries report `SMP server v7.0.1.0` / `SimpleX XFTP server v7.0.1.0`
  (simplexmq stable tag v7.0.1, released 2026-07-31).
- Standard Android clients (v6.x / v7.x) are compatible with this server
  version. **Version mismatch is almost NEVER the cause of "client can't see
  my server"** — do not burn time upgrading servers to "fix" client
  visibility. Diagnose storage/network/tor first.

## THE classic symptom: "client sees SMP but not XFTP"
Root cause in this session was NOT version, NOT tor, NOT the onion — it was
the xftp **storage directory**.

### xftp storage-path trap
`xftp-server` reads `path =` under the `[FILES]` section of
`file-server.ini`. If that directory does NOT exist (or isn't writable by the
xftp process uid), the server STILL:
- binds `:5225` and answers the TLS handshake,
- passes onion reachability / "Test" TCP+TLS probes (so it looks alive!),
BUT every file transfer fails server-side with:
```
[ERROR] receiveFile error: /srv/xftp/<hash>==: does not exist (No such file or directory)
```
The client therefore behaves as if xftp is "not connected / dead" while SMP
( which needs no storage dir) works fine. This is the exact Start9-
documented bug ("xftp-server: file-server-store.log: openFile: does not
exist").

### Fix
1. In `~/ParanoidX/native/xftp/etc/file-server.ini` set
   `path = /home/thomas/ParanoidX/native/xftp/files`
   (NOT `/srv/xftp` — that path doesn't exist on this host).
2. `mkdir -p <that dir> && chmod 700 <that dir> && chown <service user> <that dir>`
3. `systemctl --user restart paranoidx-xftp`
4. Confirm: `journalctl --user -u paranoidx-xftp -n 20` shows NO more
   `receiveFile error` lines and `binding to [::]:5225`.

## Adding the server in a standard SimpleX Android client
Settings → Network & servers → Your servers → **XFTP servers** → Add server
→ paste the onion hostname (port 443; torrc maps `HiddenServicePort 443
127.0.0.1:5225`) → **Test** → should report "connected". Then send a file
through your relay to confirm end-to-end. (SMP added the same way under
"SMF servers".)

## Onion address locations
`~/.local/share/ParanoidX/tor/hidden_services/{smp,xftp,dashboard,auditor,ice}/hostname`
Each is published via `HiddenServicePort` in `tor/torrc-server`
(e.g. `HiddenServicePort 443 127.0.0.1:5225` for xftp).

## Verifying without a client
- TCP+TLS dial to `<xftp-onion>:443` through `socks5 127.0.0.1:9050` proves
  the tor mapping + cert are fine (recipe in `references/onion-forensics-
  triple-tor.md`). This PASSING while transfers fail = storage-path bug
  above, not a network problem.
- Actual file send/receive requires the storage dir fix; there is no CLI
  `upload` shortcut — exercise it from a real client.

## Gotchas
- `storage_quota` in `[FILES]` is fine at `20gb`; the quota line is not the
  bug. Only the `path` line matters.
- xftp needs the storage dir writable at STARTUP; a 700 dir owned by the
  service user is correct and matches the hidden_services 700 permission
  convention (tor refuses to start if those are 775).
