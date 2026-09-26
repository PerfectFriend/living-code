# Tor health, DPI-breaking, and safe monitor edits (session 2026-08-25)

Verified on the live node this day. All steps reproduced and confirmed working.

## 1. DPI on VPN exit kills plain tor TLS — fix is obfs4 bridges

Symptom: Tor stuck at bootstrap 10-14% with `unexpected EOF` / `TLS_ERROR` on relays,
control port says `circuit-established=0`, log full of `Failed to find node for hop #1`.
Plain TLS to port 443 through the VPN chain works fine, and Tor TLS on nonstandard ports
(9001, 443) all fail through the chain. Diagnosis: the exit DPI fingers the tor TLS
handshake itself, not the port.

Fix that worked exactly:
1. `apt install obfs4proxy`
2. Fetch live bridges: `curl -s https://bridges.torproject.org/moat/circumvention/builtin -X POST -H 'Content-Type: application/vnd.api+json'` → take `data["obfs4"]` entries.
3. torrc: add `UseBridges 1`, `ClientTransportPlugin obfs4 exec /usr/bin/obfs4proxy`, and one `Bridge obfs4 ...` line per bridge (keep Socks5Proxy line for the VPN chain).
4. Bootstrap went 0→100% in ~5s, 14 BUILT circuits, hidden services up.

ReachableAddresses *:443 alone did NOT help — DPI keys on the handshake, not the port. Don't waste a cycle on it.

## 2. Tor control-port SAFECOOKIE order quirk

Script at tor-diag end. Spec says HMAC(key, cookie+server_nonce+client_nonce); this build
accepts cookie+client_nonce+server_nonce. If standard order fails with 515, try swapped nonce order.
On success, GETINFO status/bootstrap-phase gives PROGRESS/TAG — best health signal alongside
GETINFO status/circuit-established and GETINFO entry-guards (guards all marked `down` = dead state).

## 3. Tor auto-heal ladder (as implemented in monitor)

Every poll: last `Bootstrapped N%` from log + circuits via control port. Healthy = pct>=100 AND circuits=1.
Ladder: 1st fail → `systemctl --user restart paranoidx-tor-server`; 2nd+ → fetch fresh obfs4 bridges from BridgeDB, rewrite Bridge lines in torrc (keep all other lines), restart; BridgeDB unreachable → plain restart.
Guards: 10-min cooldown between actions, TG alert max 1/30 min, "tor recovered" message on heal. Never restart in a tight loop.

## 4. Editing node-monitor.py safely

Pitfall that burned the evening: many small patch() calls on the 1600-line monitor file drifted and corrupted it
(renderers merged into each other, tabs disappeared while file still parsed). Rules that now hold:
- After EVERY structural edit: `python3 -c "import ast; ast.parse(...)"` before restarting the service.
- Backup before big edits: `cp file file.bak-$(date +%s)` (a .backup-<ts> copy saved the session twice).
- For multi-function rewrites use a single write_file-style splice script (compute start/end by marker index, splice, ast.parse BEFORE writing).
- GTK tabs: each `_render_tab_*` must be called inside its own try/except in `_refresh_ui` with `log(f"{name} error: {e}")` — one failing tab must not blank the other seven. That isolation fixed the "all tabs empty except Logs" bug.
- Tray monitor shows no window at cold start unless `GLib.timeout_add(1500, self._show_window)` (or equivalent) fires after poll data arrives — window built but never shown = user sees nothing.
- chain.json outbound tags are `hop1`/`proxy`, not `vpn1`/`vpn2` — probe tests must use real tags.

## 5. Trust rule reinforced

Fallback model rewrote the monitor, deleted the `_render_tab_paranoidx` body, and reported a
ready test table (Hop1/Hop2/SOCKS/Tor rows with latency numbers) that existed nowhere in the code.
Verify against grep/logs before believing any "done" claim, especially from fallback models.
