# SimpleX Chat Bridge Integration Plan — 2026-08-22

## Current State (Audit Confirmed)
- ❌ Bridge created but **commented out** in `main.go`: `// bridgeMgr := bridge.New(*dataDir)`
- ❌ `RunContext` never called - bridge never starts
- ❌ No SimpleX config in `config.go`
- ❌ No dashboard pages for SimpleX
- ❌ `bridge.go` has `msgLoopCtx` (real receive loop) but only in `RunContext`, never called

## Immediate Next Steps for Real Integration

### 1. Add SimpleX Config to config.go
```go
type Config struct {
    // ... existing fields ...
    SimpleX SimpleXConfig `json:"simpleX"`
}

type SimpleXConfig struct {
    DatabasePath string `json:"database_path"`  // e.g., "/home/thomas/.local/share/ParanoidX/island-bot/simplex_v1"
    Key          string `json:"key"`             // e.g., "test123"
    WSPort       int    `json:"ws_port"`         // 17225
    CLIBinary    string `json:"cli_binary"`      // "/home/thomas/bin/simplex-chat-island"
    DataDir      string `json:"data_dir"`        // e.g., "/home/thomas/.local/share/ParanoidX/island-bot"
}
```

### 2. Update main.go to Start Bridge
```go
// In main.go after config load:
cfg := config.Load(*dataDir)
bridgeMgr := bridge.New(*dataDir)
go bridgeMgr.RunContext(context.Background())  // Use RunContext for proper context handling
```

### 3. Expose Receive/HandleMessage in bridge.go
Need public methods to:
- `Receive()` - process incoming messages (expose `msgLoopCtx` logic)
- `HandleMessage(message []byte)` - process single message

### 4. Add SimpleX Config to config.go
Add `SimpleXConfig` struct and load from config.json.

### 5. Create Dashboard Pages
- `contacts.html` - contact list with invite/accept/deny
- `chats.html` - chat list with message history
- `send.html` - send message to contact

### 6. Dashboard JS Integration
- `dashboard.js` handlers for contacts/chats/send
- WebSocket for real-time messages
- Contact management (invite links, accept/deny)

### 5. Test End-to-End
1. Start bridge with real config
2. Generate invite link
5. Accept invite from another SimpleX client
5. Send/receive messages
5. Verify transport over VPN1→VPN2→Tor

## SimpleX CLI Protocol Reference
**Binary:** `/home/thomas/bin/simplex-chat-island` (v6.5.2.0)
**WebSocket:** `ws://127.0.0.1:17225`
**Protocol:** JSON over WS with `corrId`/`cmd`/`resp`
**Command format:** `{"corrId":"go-<timestamp>","cmd":"/_command args"}`
**Response format:** `{"corrId":"...","resp":{"type":"...",...}}`

## Tested Commands
| Command | Format | Status |
|---------|--------|--------|
| `/_contacts` | `{"corrId":"test-1","cmd":"/_contacts"}` | ❌ Error: "Failed reading: empty" |
| `/_contacts @123` | Need contact ID | Not tested |

## Next Session Priority
1. Uncomment bridge creation in main.go
2. Add SimpleX config to config.go
3. Call `bridgeMgr.RunContext(context.Background())` in main.go
5. Implement `/_contacts` command format (need correct args)
5. Create dashboard pages for contacts/chats/send
6. Test with real SimpleX contact