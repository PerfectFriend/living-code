# Protocol Activation System (Dashboard + API)

## Overview
The Protocol Activation System allows users to enable/disable individual VPN protocols via the Dashboard UI and API. Each protocol can be toggled independently, and only protocols with imported configs can be activated.

## Dashboard UI (Config tab → Protocol Activation)

### VPN1 Protocols
- WireGuard, OpenVPN, Hysteria2 — each with toggle switch

### VPN2 Protocols
- VLESS, VMess, Trojan, Shadowsocks, Hysteria2, WireGuard — each with toggle switch

### Visual Indicators
- Green border = enabled
- Gray border = disabled
- Switch disabled (disabled) if config not imported for that protocol

## Backend API

**Endpoint:** `POST /api/bridge/protocol/toggle`

**Request Body:**
```json
{
  "vpn_type": "vpn1|vpn2",
  "protocol": "openvpn|wireguard|hysteria2|vless|vmess|trojan|shadowsocks",
  "enabled": true|false
}
```

**Response:**
```json
{ "ok": true, "message": "protocol enabled/disabled" }
```

## Protocol State Persistence

Saved to `protocols.json` in each VPN type directory:
- `/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/protocols.json`
- `/home/thomas/.local/share/ParanoidX/client-bridge/vpn2/protocols.json`

Format: `{ "openvpn": true, "wireguard": false, "hysteria2": true }`

## Dashboard UI (Config tab → Protocol Activation)

- New sections "🔌 Protocol Activation (VPN1)" and "🔌 Protocol Activation (VPN2)"
- Toggle switches with CSS animation
- Switch disabled if no config imported for that protocol
- Auto-load on Config tab open via `loadVpn1Protocols()`, `loadVpn2Protocols()`

## Backend Implementation

- `BridgeProtocolToggleHandler` in `internal/api/bridge_chain.go`
- `toggleProtocol()` helper saves to `protocols.json`
- Route registered in `api.go`: `mux.Handle("/api/bridge/protocol/toggle", BridgeProtocolToggleHandler())`

## Dashboard JavaScript Functions

- `loadVpn1Protocols()`, `loadVpn2Protocols()` — render protocol cards with switches
- `toggleProtocol(vpnType, protocolId, enabled)` — calls API, shows toast, reloads UI
- CSS switch component with animation
- Added to `loadConfigTab()` Promise.all()

## Supported Protocols

### VPN1 (Outer Layer)
| Protocol | Port | Config Method |
|----------|------|---------------|
| WireGuard | 10817 | `wg-quick up <config>` |
| OpenVPN with DCO | 1194 | `openvpn --config <config>` |
| Hysteria2 | 10818 | `hysteria2 client -c <config>` |

### VPN2 (Inner Layer)
| Protocol | Port | Config Method |
|----------|------|---------------|
| VLESS + Reality | 10813 | Xray inbound |
| VMess | 10814 | Xray inbound |
| Trojan | 10815 | Xray inbound |
| Shadowsocks | 10816 | Xray inbound |
| Hysteria2 | 10818 | Xray inbound |
| WireGuard | 10817 | Xray inbound |

## Protocol State Files
- `/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/protocols.json`
- `/home/thomas/.local/share/ParanoidX/client-bridge/vpn2/protocols.json`

Format: `{ "openvpn": true, "wireguard": false, "hysteria2": true }`

## Dashboard UI Updates
- New sections "🔌 Protocol Activation (VPN1)" and "🔌 Protocol Activation (VPN2)" in Config tab
- Toggle switches with CSS animation
- Switch disabled if no config imported for that protocol
- Auto-load on Config tab open via `loadVpn1Protocols()`, `loadVpn2Protocols()`

## JavaScript Functions
- `loadVpn1Protocols()`, `loadVpn2Protocols()` — render protocol cards with switches
- `toggleProtocol(vpnType, protocolId, enabled)` — calls API, shows toast, reloads UI
- CSS switch component with animation
- Added to `loadConfigTab()` Promise.all()

## Backend Implementation
- `BridgeProtocolToggleHandler` in `internal/api/bridge_chain.go`
- `toggleProtocol()` helper saves to `protocols.json`
- Route registered in `api.go`: `mux.Handle("/api/bridge/protocol/toggle", BridgeProtocolToggleHandler())`