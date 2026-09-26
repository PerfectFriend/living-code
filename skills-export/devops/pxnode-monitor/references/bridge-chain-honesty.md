# Bridge Chain Honesty Fix

## Problem
The monitor's `_render_tab_paranoidx` function previously displayed the status of VPN layers (VPN1, VPN2, Tor) based solely on the `bridge_layers` dictionary from `/api/system/status`. This could lead to misleading indicators:
- The node might report `vpn2: up` even when VPN2 was not actually part of the active chain (e.g., after removing VPN2 from the configuration).
- Conversely, if the node failed to return a status for a configured layer, the monitor would show "данные цепочки недоступно" despite the layer being configured.

## Solution
Updated `_render_tab_paranoidx` to:
1. Always display three conceptual layers in fixed order: **VPN1 → VPN2 → Tor**.
2. Determine which layers are **configured** in the node's actual `chain.json`:
   - VPN1 configured if an outbound with tag `"hop1"` exists.
   - VPN2 configured if an outbound with tag `"proxy"` exists.
   - Tor is always considered configured (as the final hop).
3. For each layer:
   - If configured: show the real status from `bridge_layers` (or `"unknown"` if missing).
   - If not configured: show `"down"` (disabled) regardless of what `bridge_layers` reports.
4. This ensures the monitor honestly reflects the configured chain, not just the node's internal health checks.

## Result
- When VPN2 is removed from the chain (no `"proxy"` tag in `chain.json`), the monitor consistently shows VPN2 as **down** (🔴), even if the node's `bridge_layers` still reports `vpn2: up`.
- When all layers are configured, the monitor shows their actual statuses from the node.
- The monitor no longer displays stale or misleading layer statuses.

## Reference
See the updated `_render_tab_paranoidx` function in `/home/thomas/bin/node-monitor.py` for the implementation details.