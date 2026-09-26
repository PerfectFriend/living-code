# Honest Service Indication in PXNode Monitor

## Problem
The monitor can show misleading status indicators if it:
- Trusts service status reports from the node without verifying actual listening state or process status.
- Relies on stale or unused services (e.g., leftover Docker containers) that appear in monitoring output but are not part of the active configuration.
- Shows services as "up" based on node health checks when the actual service port is not listening or the process is not running.

This leads to false confidence or unnecessary alarms, violating the user's principle of zero fake functionality.

## Solution
Ensure the monitor's service indication is honest by following these practices:

1. **Configured vs. Actual State Separation**
   - For each conceptual service (e.g., VPN1, VPN2, Tor, TURN, SMP, XFTP), determine what *should* be running based on the node's active configuration (e.g., `/home/thomas/.local/share/ParanoidX/vpnchain/chain.json`, systemd unit status, or explicit enable flags).
   - Only show a service as potentially "up" if it is configured to run.
   - If a service is not configured, always indicate it as "down" or "disabled", regardless of what the node reports or what stray processes might be listening.

2. **Verify Actual State, Not Just Reports**
   - For configured services, verify actual state through:
     - Listening ports: Use `socket.create_connection(('127.0.0.1', port), timeout=1)` for TCP services.
     - Process status: Check `running` field from `/api/system/status.processes` or equivalent native checks (e.g., `systemctl is-active` for systemd services, `pgrep` for processes).
     - Health endpoints: For services with health checks (e.g., Docker containers), verify via appropriate inspection (`docker inspect`, `systemd` status, etc.).
   - Do not rely solely on the node's internal `bridge_layers` or similar summary fields if they can be stale or misleading.

3. **Eliminate Sources of False Signals**
   - **Docker containers**: Stop and remove any containers not part of the current native service setup. Use `docker stop <container> && docker rm <container>`. Ensure no `docker-compose.yml` or systemd units are left that could restart them.
   - **Systemd units**: Disable and mask any stray units that start unwanted services. Check `~/.config/systemd/user/` and `/etc/systemd/system/`.
   - **Configuration drift**: Regularly compare expected services (from config files like `chain.json`, systemd unit lists) with actually running services (via `ss -tuln`, `ps aux`, `docker ps`, `systemctl list-units`).
   - **Prefer native services**: When both Docker and native systemd versions of a service exist (e.g., `paranoidx-coturn.service` vs `docker/ParanoidX-tor`), use the native version and ensure the Docker container is stopped/removed.

4. **Monitor-Specific Practices**
   - In the Services tab (`_render_tab_services`):
     - Use a fixed list of expected services/ports based on documentation or configuration.
     - For each, check actual listening state via socket connection (as done in the monitor's `self_probe` dictionary).
     - Show 🟢 only if listening and expected to be running; 🔴 if not listening but expected; omit or show as disabled if not expected.
   - In the ParanoidX tab (`_render_tab_paranoidx`):
     - As implemented in the bridge-chain-honesty fix: derive configured layers from `chain.json` and show real status only for configured layers.
   - In the Audit tab and others: verify data sources are current and relevant.

## Result
- The monitor's indicators accurately reflect which services are actually configured and running.
- No false "up" indicators from stale Docker containers, misconfigured nodes, or stale health reports.
- Alerts are triggered only by genuine state changes in the active service set.
- User can trust the monitor's display as a faithful representation of the node's operational state.

## Reference
See the implemented logic in:
- `_render_tab_paranoidx` in `/home/thomas/bin/node-monitor.py` (VPN chain honesty)
- `_render_tab_services` in `/home/thomas/bin/node-monitor.py` (service/port probing with `self_probe`)
- The Docker cleanup performed in this session: stopping and removing `hermes-4d092df6`, `hermes-31d27668`, `ParanoidX-coturn`, `ParanoidX-xray` while preserving SuperGuard containers.