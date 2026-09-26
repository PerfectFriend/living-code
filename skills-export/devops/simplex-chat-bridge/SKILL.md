---
name: simplex-chat-bridge
description: SimpleX Chat bridge via WebSocket for PXNode transport.
trigger: "When working with SimpleX Chat bridge, debugging WebSocket connections, implementing CLI commands, or integrating SimpleX protocol into Go backend."
---

# SimpleX Chat Bridge Integration

## Overview
Integration patterns for SimpleX Chat bridge in PXNode transport layer. The bridge connects Go backend to SimpleX Chat network via WebSocket to `simplex-chat-island` CLI.

## Architecture
```
Go Backend → bridge.go (WebSocket) → simplex-chat-island CLI → SimpleX Network
```

## Key Components

### 1. Bridge Implementation (`internal/bridge/bridge.go`)
- WebSocket connection to `simplex-chat-island` on port 17225
- Command/response correlation via `corrId`
- Auto-reconnect with exponential backoff
- Message loop handling `newChatItems`, `userContactLinkCreated`, `contactRequest`

### 2. Command Format (CRITICAL)
```json
{"corrId": "unique-id", "cmd": "/contacts"}  // CORRECT
{"corrId": "unique-id", "cmd": "/_contacts"}  // WRONG - fails "Failed reading: empty"
```
Use plain CLI commands: `/contacts`, `/help`, `/c`, `/g`, `/f`, `/ad`, `/c <invite>`

### 3. SimpleX Chat CLI
- Binary: `/home/thomas/bin/simplex-chat-island`
- WebSocket server on port 17225
- DB: `simplex_v1_chat.db` + `simplex_v1_agent.db`
- Flags: `-d` (db), `-k` (key), `-p` (port), `-x` (Tor), `-e` (execute)

## Debugging Patterns

### WebSocket Test
```python
async with websockets.connect("ws://127.0.0.1:17225") as ws:
    await ws.send(json.dumps({"corrId": "test-1", "cmd": "/contacts"}))
    response = await asyncio.wait_for(ws.recv(), timeout=5)
```

### Common Errors
| Error | Cause | Fix |
|-------|-------|-----|
| "Failed reading: empty" | Wrong command format | Use `/cmd` not `/_cmd` |
| "bad chat command" | Unknown command | Check CLI help |

## Documentation (in `docs/simplex-protocol/`)
- `agent-protocol.md` - SMP agent API, events
- `simplex-chat.md` - Chat protocol, message formats
- `CLI.md` - CLI usage, commands
- `channels-*.md` - Channel protocol

## Bridge Chain Integration (`bridge_chain.go`)
Implemented functions:
- `executeBridgeCommand` - Runs `client-bridge.sh` via `exec.Command`
- `importConfigFromURL` - Parses vmess://, vless://, trojan://, ss:// URLs
- `getLogs` - Reads log files with filtering
- `runConfigScan` / `fetchSubscriptions` - Config scanning
- `getTorStatus` - Real Tor PID + onion reachability check
- `getChainStatus` - Real VPN1→VPN2→Tor chain check
- `isProcessRunning` - Real process check via `os.FindProcess().Signal(syscall.Signal(0))`

## Pitfalls Fixed
1. **Command Format**: Use `/cmd` not `/_cmd` (was causing "Failed reading: empty")
2. **Placeholder Functions**: All stubs in `bridge_chain.go` implemented
3. **Process Checking**: Real check via `os.FindProcess().Signal(syscall.Signal(0))`
4. **Tor/Chain Status**: Real checks instead of hardcoded `false`
5. **Dead Code Removed**: `internal/paranoidx/`, `internal/transport/`, Isle legacy store files