# PX Roulette Implementation Walkthrough

## File Structure

```
/home/thomas/ParanoidX/internal/apps/px-roulette/
├── px_roulette.go      # Main application (1182 lines)
└── web/
    └── index.html      # Embedded web UI (in px_roulette.go as const)
```

## Key Components

### 1. PXRouletteApp Struct

```go
type PXRouletteApp struct {
    mu          sync.RWMutex
    ctx         context.Context
    cancel      context.CancelFunc
    server      *http.Server
    config      *RouletteConfig
    store       *store.DB
    dataDir     string
    started     bool
    port        int
    
    // Matching state
    activeUsers map[string]*UserSession    // userID -> session
    waitingPool map[string][]string        // groupKey -> waiting userIDs
    connections map[string]string          // userID -> matched userID (bidirectional)
}
```

### 2. Matching Logic (tryMatchLocked)

```go
func (a *PXRouletteApp) tryMatchLocked(session *UserSession) bool {
    groupKey := GroupKey(session.Tags, session.Lang, session.Geo)
    waiting := a.waitingPool[groupKey]
    
    for i, waitingID := range waiting {
        if waitingID == session.UserID { continue }
        other, ok := a.activeUsers[waitingID]
        if !ok || other.Status != "waiting" { continue }
        
        // Match found!
        session.Status = "matched"
        session.MatchedWith = waitingID
        other.Status = "matched"
        other.MatchedWith = session.UserID
        
        a.connections[session.UserID] = waitingID
        a.connections[waitingID] = session.UserID
        a.waitingPool[groupKey] = append(waiting[:i], waiting[i+1:]...)
        
        if a.config.SimplexEnabled {
            a.notifyViaSimpleXLocked(session, other)
            a.notifyViaSimpleXLocked(other, session)
        }
        return true
    }
    
    a.waitingPool[groupKey] = append(waiting, session.UserID)
    return false
}
```

### 3. Session Lifecycle

```
NEW MATCH REQUEST
       │
       ▼
  [WAITING] ──timeout──► [ENDED]
       │
       │ match found
       ▼
  [MATCHED] ──user clicks "Next"──► [WAITING] (new match)
       │
       │ user clicks "Chat"
       ▼
  [CHATTING] ──WebRTC via SimpleX──► [ENDED]
       │
       │ user clicks "End"
       ▼
  [ENDED] (cleanup: remove from pools, notify partner)
```

### 4. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/roulette/match` | Start matching with preferences |
| POST | `/api/roulette/next` | Skip current match, find new |
| POST | `/api/roulette/end` | End session |
| GET | `/api/roulette/status?user_id=X` | Get user session status |
| GET/PUT | `/api/roulette/user/{id}` | Get/update user profile |
| GET | `/api/roulette/tags` | Popular tags with counts |
| GET | `/api/roulette/groups` | Active groups with stats |
| GET | `/api/roulette/config` | Get app config |
| GET | `/roulette/` | Web UI |

### 5. Web UI Features

- Tag input with chip display (add/remove)
- Language selector (8 languages)
- Geo selector (Premium: 9 regions)
- Real-time status polling (3s interval)
- Stats dashboard (waiting/chatting/groups)
- Match flow: Setup → Waiting → Matched → Chatting

### 6. Premium Gating

```go
// In handleMatch:
if !a.config.PremiumFeatures && (req.Geo != a.config.DefaultGeo || len(req.Tags) > 1) {
    common.WriteError(w, http.StatusForbidden, "Premium features required for geo/multi-tag")
    return
}
```

### 7. Cleanup Loop

```go
func (a *PXRouletteApp) cleanupLoop() {
    ticker := time.NewTicker(60 * time.Second)
    for {
        select {
        case <-a.ctx.Done(): return
        case <-ticker.C: a.cleanupExpired()
        }
    }
}

func (a *PXRouletteApp) cleanupExpired() {
    // Remove sessions older than SessionTimeout
    // Remove empty waiting pools
}
```

## Integration Points

| Component | Role |
|-----------|------|
| PX Chat | SimpleX client for sending match invites |
| PX Tunnel | TURN servers for WebRTC ICE |
| App Store | Premium flag distribution |
| Config | `SimplexEnabled`, `SimplexHost`, `MatchTimeout`, `SessionTimeout` |

## Testing Notes

- Unit: `GroupKey`, `tryMatchLocked` with mock pools
- Integration: 2+ instances + real SimpleX bridge
- Chaos: Kill mid-match, verify partner gets "partner_skipped"
- Load: 10k waiters, 100 groups, measure match latency