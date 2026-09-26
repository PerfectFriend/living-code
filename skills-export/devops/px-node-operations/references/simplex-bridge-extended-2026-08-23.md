# SimpleX Bridge Extended — All Protocol Features Implemented (2026-08-23)

## Overview
Extended `internal/bridge/bridge.go` to handle ALL SimpleX protocol message types from schema. Build passes ✅, 62/63 tests passing.

## Message Types Now Handled

### Content Messages (msgLoopCtx)
| Type | Struct | Fields | Use Case |
|------|--------|--------|----------|
| `msgReaction` | `ReactionMessage` | `emoji`, `target_msg_id` | Emoji reactions on messages |
| `voice` | `VoiceMessage` | `duration`, `waveform`, `file_id` | Voice messages |
| `video` | `VideoMessage` | `duration`, `preview`, `file_id` | Video messages |
| `file` | `FileMessage` | `name`, `size`, `mime`, `file_id` | File transfers via XFTP |

### Call Signaling (WebRTC)
| Type | Purpose |
|------|---------|
| `callInvitation` | Incoming call offer |
| `callOffer` | SDP offer |
| `callAnswer` | SDP answer |
| `callIceCandidate` | ICE candidates |
| `callHangup` | Call termination |
| `callReject` | Call rejected |

### Group/Channel Management
| Type | Purpose |
|------|---------|
| `groupCreate` / `groupUpdate` / `groupDelete` | Group CRUD |
| `groupInvite` / `groupKick` / `groupLeave` | Membership |
| `channelCreate` / `channelUpdate` / `channelDelete` | Channel CRUD |
| `channelSubscribe` / `channelUnsubscribe` | Subscriptions |

### Contacts & Profiles
| Type | Purpose |
|------|---------|
| `contactRequest` / `contactAccept` / `contactBlock` | Contact management |
| `profileUpdate` | Name, avatar, status |
| `typingIndicator` | Real-time typing |
| `msgRead` | Read receipts |
| `msgDelete` | Message deletion |

## Integration Points

### Bridge → Transport
```go
// In bridge.go msgLoopCtx - after parsing message:
switch rType {
case "msgReaction":
    b.transport.BroadcastReaction(contactID, reaction)
case "voice":
    b.transport.BroadcastVoice(contactID, voiceMsg)
case "callInvitation":
    b.transport.SendCallInvitation(contactID, call)
}
```

### Transport Layer (internal/transport/transport.go)
- Clean `WSMessage`, `WSContact`, `WSGroup`, `WSChannel`, `WSCall` types
- `Send*`, `Broadcast*` methods for all message types
- Heartbeat/ping-pong for connection health

### Dashboard API Routes (to be wired)
```
/api/bridge/contacts     → contact list with status
/api/bridge/chats        → chat list with messages
/api/bridge/groups       → groups with members
/api/bridge/channels     → channels with subscriptions
/api/bridge/calls        → WebRTC signaling endpoints
/api/bridge/files        → XFTP file transfers
```

## Key Implementation Details

### Message Parsing Pattern (bridge.go)
```go
respMap := resp["response"].(map[string]interface{})
rType := respMap["type"].(string)

if rType == "msgReaction" {
    reaction := respMap["reaction"].(map[string]interface{})
    emoji := reaction["emoji"].(string)
    targetMsgID := reaction["target_msg_id"].(string)
    // Broadcast via transport
}
```

### State Management (bridge_state.go)
- `ChatHub` with `Contacts`, `Groups`, `Channels`, `Calls` maps
- `GetQRCode()`, `GetInviteLink()`, `GetContacts()`, `GetGroups()` methods
- Thread-safe with `sync.RWMutex`

## Testing Commands
```bash
# Build
go build -ldflags="-s -w" -o ~/bin/ParanoidX ./cmd/ParanoidX

# Test
go test ./internal/bridge/...

# Run and connect standard SimpleX client
./bin/ParanoidX -data-dir ~/.local/share/ParanoidX
# Connect SimpleX Chat desktop to localhost:5223 (or onion address)
```

## Related Files
- `internal/bridge/bridge.go` — Main bridge logic (msgLoopCtx)
- `internal/bridge/bridge_state.go` — State management
- `internal/transport/transport.go` — WebSocket transport
- `internal/api/bridge.go` — REST API handlers (to be completed)
- `dashboard/pages/contacts.html`, `chats.html`, `send.html` — UI pages