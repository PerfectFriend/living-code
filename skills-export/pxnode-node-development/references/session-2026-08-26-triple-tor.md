# Triple-tor incident & node health inspection (night 2026-08-26)

Full transcript-style summary of the session where "тор так и не починили"
turned into a three-layer root cause. Complements
`pxnode-node-development/references/onion-forensics-triple-tor.md` (the
reusable playbook). This file preserves the narrative + exact evidence chain.

## Timeline of causes

1. **System tor@default squatting :9050 since Aug 23.** Started at boot before
   everything else; bare client with default SocksPort. All monitor onion
   tests (`socks5 :9050`) silently dialed the WRONG tor → `0x01` on every
   service. Invisible in `ss -tlnp` because it runs as `debian-tor`.
   Evidence: /proc inode scan showed listener held by hidden foreign uid;
   `ps -o user -p <pid>` revealed debian-tor; `/etc/tor/torrc` had all
   HiddenService lines commented.
   Fix executed by user: `sudo systemctl stop tor@default tor.service &&
   sudo systemctl disable tor@default tor.service`.

2. **My own regression: binary built from wrong tree.** The previous day's
   deploy used XAudit/PXNode (canonical copy) which LACKED internal/vpnchain —
   so :10815 (xray socks for the VPN1→VPN2→Tor chain) disappeared and the
   native tor, being fail-closed (`Socks5Proxy 127.0.0.1:10815`), bootstrapped
   but built no circuits. Detection: `strings ParanoidX.bin.bak | grep -c
   chain.json` = 2, new binary = 0. Fix: rebuilt from live ~/ParanoidX tree
   (+ deadlock/Enabled fixes re-applied), redeployed; `[vpnchain] chain UP`,
   exit IP NL via :10815.

3. **hidden_services/auditor perms 775.** Tor refuses to start:
   "Permissions on directory ... are too permissive" → "Failed to configure
   rendezvous options". The unit sat in `activating (auto-restart)` while the
   journal carried the real reason. Fix: `chmod 700`. Lesson: ALWAYS read
   `journalctl --user -u paranoidx-tor-server` when the unit loops — systemd
   status alone says only "exit-code".

## Final verified state (manual dials through native :9050)

- smp :5223 TCP OK (~1 s)
- xftp :443 TCP+TLS1.3 OK (ChaCha20-Poly1305) — note py3.14 removed
  ssl.wrap_socket; use ssl.create_default_context()
- auditor :80 TCP OK (26 s cold circuit; retry twice before failing a test)
- dashboard :80 TCP OK (13 s)
- ice :8000 honestly RED: node moved to :18000, port 8000 reserved for a
  future icecast deployment. Monitor truthfully reports absence of service.
- DNS through tor works: `dig @127.0.0.1 -p 5353 <onion>` returns automap.

## Port map settled this night

| Port | Owner | Notes |
|---|---|---|
| 18000 | ParanoidX node API/dashboard | moved off 8000 |
| 18081 | llama-server | moved off 8080 (was colliding) |
| 8000 | reserved icecast | ice onion stays red until deployed |
| 5223 / 5225 | native smp-server / xftp-server units | match torrc mappings |
| 9050 / 9051 / 5353 | native paranoidx-tor-server | SOCKS / control(cookie) / DNS |
| 10815 | xray vpnchain inbound | tor's Socks5Proxy, fail-closed |
| 3000/3001 | SuperGuard dashboard/API | untouched |
| 8888–8890 | superguard-mediamtx (docker) | do not give to llama |

## Process lessons

- Composite shell commands (edit+restart chains, heredoc appends) repeatedly
  hit the approval gate with the user typing elsewhere; timeouts looked like
  refusals. Working pattern: single-purpose commands, file tools instead of
  shell redirection, one clarify() batching destructive steps.
- clarify() with empty user_response means "user is mid-typing", not "no".
  Proceed with read-only work; never treat silence as consent for restarts.
- KURILKA.md is append-only and shared; use patch anchored on the LAST entry,
  and expect external edits between reads (the file lives in the vault via
  symlink; other agents write concurrently).
