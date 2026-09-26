---
name: pxnode-monitor
description: Use for PXNode monitor.py, node health, TG alerts, restarts.
version: 1.0.0
author: Hermes session 2026-08-24
platforms: [linux]
metadata:
  hermes:
    tags: [pxnode, monitoring, systemd, telegram, self-healing]
---

# PXNode Node Monitor

Monitor for the ParanoidX transport node: real-time health of all services,
Telegram alerting on state changes, and safe auto-restart with loop protection.

Canonical files:
- `/home/thomas/bin/node-monitor.py` (running copy; also committed to repo root)
- unit `~/.config/systemd/user/ParanoidX-node-monitor.service`
- detailed reference: `references/monitor-v2.md` (gotchas, health model, debug checklist)
- `references/bridge-chain-honesty.md` (explanation of the honesty fix for VPN layers)
- `references/monitor-logging-alerts.md` (logging suppression and TG alerts for service lifecycle)

Hard rules learned live (see reference before touching the poller):\n1. Check `pgrep -af` WHICH script file actually runs — a stale USB-backup path in the\n   systemd unit silently ignores all edits to ~/bin.\n2. Never call `psutil.cpu_percent(interval=N)` on the poller thread — it hung the whole\n   monitor; use `interval=None`.\n3. Telegram alerts only on state TRANSITIONS, never per-poll.\n4. Auto-restart only after confirmed death (3 failed polls + process absent) with\n   exponential backoff after >3 restarts/hour — user explicitly banned reboot loops.\n5. When "everything looks right but logs show the wrong thing": verify WHICH code actually\n   executes via `sudo py-spy dump --pid <PID>` and compare line numbers against the file;\n   check for stale `.pyc` in `__pycache__`; then instrument with a debug log line + restart.\n6. Monitor now includes an "Onion services" test button (real SOCKS5-CONNECT through Tor\n   :9050 per hidden service) — see references/onion-reachability-testing.md.\n7. Bridge-chain tab reads key `bridge_chain` from /api/system/status (NOT `bridge`) —\n   wrong key order made the tab show «данные цепочки недоступно» while API was healthy.\n8. Node port map (2026-08-26): node+dashboard+API = :18000 (`-listen 0.0.0.0:18000` +\n   NODE_API env in monitor unit + torrc `80→18000`, все три файла согласованно);\n   smp :5223, xftp :5225; :8000 reserved for icecast. Changing ONE of them without\n   daemon-reload → systemd runs the OLD unit file silently (warns \"unit changed on\n   disk\" — always `daemon-reload && restart`, and verify with curl, not journal text:\n   the node once logged a stale listen line from its previous run).\n9. **Monitor vs. auto‑heal**: the monitor’s job is to observe and alert, **not** to\n   automatically restart services. The user prefers zero unsolicited intervention;\n   any restart or healing must be explicitly approved. The monitor’s self‑heal logic\n   (if any) should be disabled or require explicit opt‑in.\n10. **Onion services status**: the monitor’s `_onion_services()` function correctly\n    reads native Tor hidden services from `$DATA_DIR/tor/hidden_services`. However,\n    the `_chat_servers_stats()` function historically checked Docker containers\n    (`ParanoidX-tor`, `smp`, `xftp`, `coturn`) and marked them red when exited.\n    Those containers are legacy; the real services run natively via systemd\n    (`paranoidx-smp.service`, `paranoidx-xftp.service`, `paranoidx-tor-server.service`).\n    Relying on Docker status caused false‑red onion indicators. Always cross‑check\n    systemd services when Docker containers appear down.\n11. **Bridge chain honesty**: the node’s `/api/system/status` may report `vpn2: up`\n    even when the VPN2 port (10808) is not listening. The monitor now derives the\n    real active layers from `bridge_layers` and the actual `chain.json` configuration,\n    labeling disabled layers appropriately (see the updated `_render_tab_paranoidx`).
2. Never call `psutil.cpu_percent(interval=N)` on the poller thread — it hung the whole
   monitor; use `interval=None`.
3. Telegram alerts only on state TRANSITIONS, never per-poll.
4. Auto-restart only after confirmed death (3 failed polls + process absent) with
   exponential backoff after >3 restarts/hour — user explicitly banned reboot loops.
5. When "everything looks right but logs show the wrong thing": verify WHICH code actually
   executes via `sudo py-spy dump --pid <PID>` and compare line numbers against the file;
   check for stale `.pyc` in `__pycache__`; then instrument with a debug log line + restart.
6. Monitor now includes an "Onion services" test button (real SOCKS5-CONNECT through Tor
   :9050 per hidden service) — see references/onion-reachability-testing.md.
7. Bridge-chain tab reads key `bridge_chain` from /api/system/status (NOT `bridge`) —
   wrong key order made the tab show «данные цепочки недоступны» while API was healthy.
8. Node port map (2026-08-26): node+dashboard+API = :18000 (`-listen 0.0.0.0:18000` +
   NODE_API env in monitor unit + torrc `80→18000`, все три файла согласованно);
   smp :5223, xftp :5225; :8000 reserved for icecast. Changing ONE of them without
   daemon-reload → systemd runs the OLD unit file silently (warns "unit changed on
   disk" — always `daemon-reload && restart`, and verify with curl, not journal text:
   the node once logged a stale listen line from its previous run).
