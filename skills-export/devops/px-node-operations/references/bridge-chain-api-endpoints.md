# Bridge Chain API Endpoints

## Overview
Complete REST API for managing the PXNode client-side bridge chain (VPN1 → VPN2 → Tor) and associated configurations.

## Base URL
`http://localhost:8080`

## Bridge Chain Endpoints

### GET `/api/bridge/status`
Returns current bridge connection status (SimpleX bridge).

**Response:**
```json
{
  "bridge": true,
  "reconnects": 0,
  "last_error": "",
  "cli_running": true
}
```

### GET `/api/bridge/chain`
Returns full bridge chain status (VPN1, VPN2, Tor, Chain connectivity).

**Response:**
```json
{
  "vpn1": {
    "configured": true,
    "running": true,
    "proto": "openvpn",
    "config": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/test.ovpn",
    "ip": "10.8.0.10"
  },
  "vpn2": {
    "configured": true,
    "running": true,
    "proto": "vless",
    "config": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn2/test.json",
    "socks_port": 10808
  },
  "tor": {
    "client_running": true,
    "socks_port": 9050,
    "onion_reachable": true
  },
  "chain": {
    "vpn1_to_vpn2": true,
    "vpn2_to_tor": true,
    "full_chain": true
  }
}
```

### POST `/api/bridge/start`
Starts the full bridge chain (VPN1 → VPN2 → Tor).

**Response:**
```json
{"ok": true, "message": "Bridge start initiated"}
```

### POST `/api/bridge/stop`
Stops the full bridge chain.

**Response:**
```json
{"ok": true, "message": "Bridge stop initiated"}
```

## Config Management Endpoints

### GET `/api/config/list?vpn=1|2|auto`
Lists available configuration files.

**Query Parameters:**
- `vpn=1` — VPN1 configs (WireGuard/OpenVPN/Hysteria2)
- `vpn=2` — VPN2 configs (Xray VLESS/VMess/Trojan/SS)
- `vpn=auto` — Auto-discovery configs from watch directory

**Response:**
```json
{
  "files": [
    {
      "name": "test.ovpn",
      "path": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/test.ovpn",
      "size": 1234,
      "mtime": "2026-08-22 10:30",
      "proto": "openvpn"
    }
  ]
}
```

### POST `/api/config/upload`
Uploads a new configuration file (multipart/form-data).

**Form Fields:**
- `file` — Config file (.conf, .ovpn, .json)
- `type` — "vpn1" or "vpn2"
- `proto` — Protocol (wireguard, openvpn, hysteria2, vless, vmess, trojan, shadowsocks)

**Response:**
```json
{"ok": true, "path": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/test.ovpn"}
```

### POST `/api/config/use`
Sets a configuration as active.

**Request Body:**
```json
{"type": "vpn1", "path": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/test.ovpn"}
```

**Response:**
```json
{"ok": true}
```

### POST `/api/config/delete`
Deletes a configuration file (cannot delete active config).

**Request Body:**
```json
{"type": "vpn1", "path": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn1/old.ovpn"}
```

**Response:**
```json
{"ok": true}
```

### POST `/api/config/import-url`
Imports a configuration from a connection URL.

**Request Body:**
```json
{
  "url": "vless://uuid@host:port?encryption=none&flow=xtls-rprx-vision&security=reality&sni=www.microsoft.com&fp=chrome&pbk=...&sid=...#Remark",
  "proto": "vless",
  "type": "vpn2"
}
```

**Supported URL schemes:** `vmess://`, `vless://`, `trojan://`, `ss://`

**Response:**
```json
{"ok": true, "path": "/home/thomas/.local/share/ParanoidX/client-bridge/vpn2/imported.json"}
```

### POST `/api/config/auto`
Saves auto-discovery settings.

**Request Body:**
```json
{
  "watch_dir": "/home/thomas/ParanoidX/configs",
  "subscriptions": [
    "https://raw.githubusercontent.com/.../subs/main.txt",
    "https://raw.githubusercontent.com/.../free-nodes.txt"
  ]
}
```

**Response:**
```json
{"ok": true}
```

### POST `/api/config/scan`
Triggers auto-discovery scan of watch directory.

**Response:**
```json
{"ok": true, "message": "Scan started"}
```

### POST `/api/config/fetch-subs`
Fetches subscription configs from configured URLs.

**Response:**
```json
{"ok": true, "message": "Fetch started"}
```

## Onion Service Endpoints

### GET `/api/onion/check?onion=<address>&port=<port>`
Checks if an onion service is reachable via Tor SOCKS5 proxy.

**Query Parameters:**
- `onion` — Onion address (e.g., `abc123.onion`)
- `port` — Port number (e.g., `80`, `5223`, `443`)

**Response:**
```json
{
  "onion": "q273p7coau3uvzeddexvdgv6andorfzvplstztheso2qcsj4yqvfzzad.onion",
  "port": 80,
  "reachable": true,
  "checked_at": 1724312345
}
```

## Tor Key Management Endpoints

### POST `/api/tor/backup-keys`
Backs up current onion keys from `hidden_services` to `tor-keys-backup`.

**Response:**
```json
{"ok": true, "message": "Keys backed up"}
```

### POST `/api/tor/restore-keys`
Restores onion keys from `tor-keys-backup` to `hidden_services`.

**Response:**
```json
{"ok": true, "message": "Keys restored"}
```

### GET `/api/tor/test-client`
Tests Tor client connectivity via onion routing.

**Response:**
```json
{
  "reachable": true,
  "checked_at": 1724312345
}
```

## Logs Endpoint

### GET `/api/logs?filter=<level>&limit=<n>`
Returns filtered logs from all sources.

**Query Parameters:**
- `filter` — Level filter: ALL, CRITICAL, ERROR, WARNING, INFO, DEBUG, REQUEST, SERVICE
- `limit` — Maximum entries (default: 100)

**Response:**
```json
{
  "logs": [
    {
      "ts": 1724312345,
      "source": "SERVICE",
      "level": "INFO",
      "msg": "Bridge chain started successfully"
    }
  ]
}
```

## Dashboard Endpoint

### GET `/`
Serves the dashboard HTML (same as `/api/dashboard`).

### GET `/api/dashboard`
Serves the embedded dashboard HTML.