---
name: p2p-simplex-matching
description: Use for P2P matching via SimpleX groups — tags/lang/geo.
version: "1.0.0"
author: "Hermes Agent"
license: "MIT"
metadata:
  hermes:
    tags: ["p2p", "simplex", "matching", "roulette", "decentralized"]
    related_skills: ["paranoidx-app-development", "simplex-chat-bridge"]
---

## When to Use

Use this skill when building P2P matching/discovery features via SimpleX groups — chat roulette, peer discovery, topic-based rooms. No central server; matching happens through SimpleX group membership.

# P2P SimpleX Group Matching

## Pattern Overview

Decentralized peer matching using SimpleX groups as "rooms". Each combination of tags/lang/geo maps to a SimpleX group. Users join groups matching their preferences; matching = picking a random online peer from the same group.

```
Tags + Lang + Geo → SimpleX Group Key: "roulette:#tag1,#tag2:lang:en:geo:us"
                                    │
                                    ▼
                        ┌───────────────────────┐
                        │  SimpleX Group/Room   │
                        │  (managed by SMP)     │
                        ├───────────────────────┤
                        │  User A (waiting)     │
                        │  User B (waiting) ◄───┼── Match!
                        │  User C (chatting)    │
                        └───────────────────────┘
                                    │
                                    ▼
                        Direct 1-1 SimpleX Invite
                        WebRTC via TURN (PX Tunnel)
```

## Core Principles

1. **No central matchmaking server** — eliminates DDoS target, single point of failure
2. **SimpleX groups = interest rooms** — SMP handles membership, presence, message routing
3. **Local state only** — each app instance tracks its own waiting pool; groups are the source of truth
4. **Premium = more group keys** — free users: 1 tag + global geo; premium: multi-tag + specific geo

## Implementation Checklist

- [ ] Group key generation: `GroupKey(tags, lang, geo)` → deterministic string
- [ ] User joins group on match request; leaves on cancel/next/end
- [ ] Matching: scan group's waiting list, pick random peer ≠ self
- [ ] Bidirectional connection map: `userID ↔ matchedUserID`
- [ ] SimpleX notification: send invite via SMP to matched peer's contact address
- [ ] Session lifecycle: waiting → matched → chatting → ended
- [ ] Cleanup: TTL-based expiry, empty group removal

## Anti-Patterns to Avoid

| ❌ Anti-Pattern | ✅ Correct Approach |
|----------------|---------------------|
| Central matchmaking API | SimpleX group membership as source of truth |
| WebSocket server for presence | SMP handles presence natively |
| Polling central server for matches | Local scan of group waiting list |
| Storing match state centrally | Ephemeral local maps + SimpleX for signaling |

## ParanoidX Integration Points

- **PX Tunnel**: Provides TURN servers for WebRTC ICE
- **PX Chat**: SimpleX client library for sending invites
- **App Store**: Premium flag gates geo/multi-tag features
- **Config**: `SimplexEnabled`, `SimplexHost`, `MatchTimeout`, `SessionTimeout`

## Example: Roulette Match Flow

```go
// 1. User requests match with preferences
req := MatchRequest{
    UserID: "user_abc",
    Tags:   []string{"crypto", "trading"},
    Lang:   "en",
    Geo:    "us",
}

// 2. Compute group key
groupKey := GroupKey(req.Tags, req.Lang, req.Geo)
// → "roulette:crypto,trading:lang:en:geo:us"

// 3. Check local waiting pool for this group
waiting := app.waitingPool[groupKey]
for _, waitingID := range waiting {
    if waitingID != req.UserID {
        // 4. Match found!
        peer := app.activeUsers[waitingID]
        // 5. Update both sessions
        session.MatchedWith = peer.UserID
        peer.MatchedWith = session.UserID
        // 6. Notify via SimpleX
        notifyViaSimpleX(session, peer)
        notifyViaSimpleX(peer, session)
        return true
    }
}

// 7. No match → add to waiting pool
app.waitingPool[groupKey] = append(waiting, req.UserID)
```

## Testing Strategy

- Unit: `GroupKey` determinism, match logic with mock waiting pools
- Integration: Spin 2+ app instances, verify cross-instance matching via real SimpleX
- Chaos: Kill one instance mid-match, verify partner gets "partner_skipped"
- Load: 10k concurrent waiters across 100 groups, measure match latency

## References

- `references/simplex-group-architecture.md` — detailed SMP group mechanics
- `references/roulette-implementation.md` — PX Roulette code walkthrough