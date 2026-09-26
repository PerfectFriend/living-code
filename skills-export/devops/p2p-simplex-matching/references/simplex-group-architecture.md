# SimpleX Group Architecture for P2P Matching

## SMP Group Mechanics

SimpleX Messaging Protocol (SMP) groups provide:
- **Membership management**: Users join/leave groups via SMP control messages
- **Presence**: Online/offline status propagated via group membership updates
- **Message routing**: Messages to group delivered to all members
- **E2E encryption**: Group messages encrypted with group key

## Group Key Format

```
roulette:{tags}:lang:{lang}:geo:{geo}
```

Examples:
- `roulette:crypto,trading:lang:en:geo:us`
- `roulette:general:lang:ru:geo:global`
- `roulette:music,gaming,tech:lang:es:geo:eu`

## Group Lifecycle

1. **Creation**: First user requesting match for a key creates the group implicitly
2. **Membership**: Users join via SMP `joinGroup` when entering waiting pool
3. **Presence**: SMP broadcasts join/leave; local app tracks online waiters
4. **Matching**: Local scan of group's waiting list (not SMP query)
5. **Cleanup**: Empty groups auto-expire after TTL (SMP handles)

## SMP API Calls (Conceptual)

```go
// Join group when user starts waiting
smpClient.JoinGroup(groupKey, userContactAddr)

// Leave group when user cancels/ends
smpClient.LeaveGroup(groupKey, userContactAddr)

// Get group members (for presence)
members := smpClient.GetGroupMembers(groupKey)

// Send direct invite to matched peer
smpClient.SendInvite(peerContactAddr, InvitePayload{
    Type: "roulette_match",
    From: userContactAddr,
    SessionID: sessionID,
})
```

## ParanoidX Integration

- **Bridge**: SimpleX bot runs as bridge service (PX Bridge app)
- **Client**: Each app instance embeds SimpleX client lib
- **TURN**: PX Tunnel provides ICE servers for WebRTC after match