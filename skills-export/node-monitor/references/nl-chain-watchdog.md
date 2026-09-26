# VPN Chain NL Watchdog (Auto-Rotation)

**When it fires:** Every 5th poll cycle (~5 minutes) in `node-monitor.py::_poll()`.

**What it does:**
1. Reads `~/.local/share/ParanoidX/client-bridge/ranking.json` — a ranking of NL+Reality+vless configs.
2. Filters configs: `reachable=true`, `proto` starts with `vless`, and `"reality"` in the URI.
3. Sorts by `speed_bps` (higher = better), then `latency_ms` (lower = better).
4. Takes the top-ranked config as the new `active_vpn1`.
5. If the current chain is dead (`socks_ok=false` or `last_error` non-empty), writes the new path to `~/.local/share/ParanoidX/vpnchain/active_vpn1`.
6. Emits a Telegram notification: `🔄 ротация: <config name>`.

**Why it exists:** The second VPN hop (VPN2) was often a dead or very slow server (e.g., `103.246.146.239:8444`) that caused Tor circuit stalls and `chain down` errors. The watchdog auto-swaps in a fresh NL+Reality config from the ranking, keeping the chain healthy without manual intervention.

**How to maintain:**
- Keep `ranking.json` up-to-date with fresh NL vless+reality configs (the ranking generator runs periodically; see `scripts/update-ranking.sh` if needed).
- If you want to freeze the current config, set `watchdog_enabled=false` in the monitor env or remove the `_eval_nl_chain()` call from `_poll()`.

**Related:**
- `references/royal-cleanup.md` — general monitor maintenance
- `skill_view(name='node-monitor')` — full skill doc with trigger/structure