# SimpleX Chat Bridge Deep Audit — 2026-08-22

## Executive Summary
**The SimpleX Chat bridge is a STUB, not a working integration.** Deep audit revealed the bridge code was written for theoretical SimpleX integration but never completed.

## Component Status Matrix

| Component | Status | Evidence |
|-----------|--------|----------|
| `bridge_chain.go` | ❌ No SimpleX integration | Zero mentions of "SimpleX" or "simplex" |
| `internal/bridge/bridge.go` | ⚠️ Partial | Has `Send`, `Connect`, `Start`, `Stop` but **NO `Receive`/`HandleMessage`** |
| `internal/api/chat.go` | ⚠️ Stub | Only `NewChatHub`, `NewChatHandler` - no real handlers |
| Dashboard pages | ❌ Missing | No `contacts.html`, `chats.html`, `send.html` |
| Config | ❌ Missing | No SimpleX config in `config.go` or `main.go` |
| `internal/api/paranoidx_handler.go` | ✅ Mentions bridge | But doesn't connect to SimpleX |

## Root Cause
The bridge code was written for a theoretical SimpleX integration but never completed. The `bridge.go` has `Send`, `Connect`, `Start`, `Stop` but **NO message receive loop** (`msgLoop` in `RunContext` is the real one but only used when `RunContext` is called, which it isn't).

## SimpleX Chat Protocol Discovery (2026-08-22)
Tested `/home/thomas/bin/simplex-chat-island` (v6.5.2.0):
- ✅ Binary exists and runs
- ✅ WebSocket on port 17225 works
- ✅ Protocol: JSON over WS with `corrId`/`cmd`/`resp` structure
- ✅ Command format: `{"corrId":"go-<timestamp>","cmd":"/_command args"}`
- ✅ Response format: `{"corrId":"...","resp":{"type":"...",...}}`
- ✅ WebSocket connects and responds to commands
- ⚠️ Commands need correct format (e.g., `/_contacts` needs proper args)

## Missing for Real Integration
1. `Receive`/`HandleMessage` in `bridge.go` to process incoming messages
2. `RunContext` must be called from `main.go` to start the bridge loop
3. SimpleX config in `config.go` (database path, keys, ports)
4. Dashboard pages: contacts, chats, send message
5. Contact management (invite links, accept/deny, QR codes)
6. End-to-end test with real SimpleX contacts

## SimpleX Chat Protocol Details
- **Binary:** `/home/thomas/bin/simplex-chat-island` (v6.5.2.0)
- **WebSocket:** `ws://127.0.0.1:17225`
- **Protocol:** JSON over WS with `corrId`/`cmd`/`resp` structure
- **Command format:** `{"corrId":"go-<timestamp>","cmd":"/_command args"}`
- **Response format:** `{"corrId":"...","resp":{"type":"...",...}}`
- **Database:** SQLite at `-d` path
- **Key:** `-k` parameter (test123 in bridge.go)
- **Port:** `-p 17225` (WebSocket port)
- **Database file:** `-d /path/to/simplex_v1`
- **Key file:** `-k test123`
- **Flags:** `-x` (expert mode), `-y` (auto-yes)

## Commands Tested
| Command | Format | Result |
|---------|--------|--------|
| `/_contacts` | `{"corrId":"test-1","cmd":"/_contacts"}` | ❌ Error: "Failed reading: empty" |
| `/_contacts @123` | Need contact ID | Not tested |

## Bridge.go Analysis
**Has:**
- ✅ `Send` - sends commands via WebSocket
- ✅ `Connect` - WebSocket dial to localhost:17225
- ✅ `Start` / `Stop` - process management
- ✅ `sendCmdFn` - command/response correlation via corrId
- ✅ `msgLoopCtx` - **THE REAL RECEIVE LOOP** (in `RunContext`)

**Missing:**
- ❌ `Receive` / `HandleMessage` public methods
- ❌ `RunContext` never called from `main.go`
- ❌ No config for SimpleX (DB path, key, port)
- ❌ No dashboard pages for SimpleX
- ❌ No contact management (invite links, accept/deny)
- ❌ No `state.SimplexCmd` registration in non-Context Run()

## Required for Real Integration
1. Call `bridge.RunContext(ctx)` from `main.go` startup
2. Add SimpleX config to `config.go`:
   ```go
   SimpleX struct {
       DatabasePath string
       Key          string
       WSPort       int
       CLIBinary    string
   }
   ```
3. Implement `Receive`/`HandleMessage` in bridge.go (expose `msgLoopCtx` logic)
4. Create dashboard pages: contacts, chats, send
5. Implement contact management (invite links, accept/deny)
6. Add dashboard.js handlers for SimpleX
7. End-to-end test with real SimpleX contacts

## Bridge Chain Integration
The bridge must integrate with `bridge_chain.go` for the VPN1→VPN2→Tor chain:
- `getBridgeChainStatus()` reads VPN1/VPN2/Tor status
- SimpleX bridge status should be part of chain status
- `state.BridgeConnected` should reflect SimpleX WebSocket connection
- `state.BridgeSendFunc` is registered but only used in `Run()` not `RunContext()`