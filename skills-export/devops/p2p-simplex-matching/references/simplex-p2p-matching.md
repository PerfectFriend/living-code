# P2P Matching via SimpleX Groups

## Architecture

PX Roulette uses **decentralized matching** via SimpleX chat groups - no central matching server that can be DDoS'd.

### Group Key Format

```
roulette:#<tag>:<lang>:<geo>
```

Examples:
- `roulette:#music:en:global` - music chat, English, global
- `roulette:#gaming:ru:eu` - gaming chat, Russian, EU region
- `roulette:#crypto:es:latam` - crypto chat, Spanish, Latin America

### Matching Flow

1. **User joins** → Picks tags (max 5), lang, geo
2. **App computes** group key from user prefs
3. **User added** to SimpleX group `roulette:#<tag>:<lang>:<geo>`
4. **App monitors** group for online peers
5. **Match found** → Random peer from waiting pool
6. **Direct invite** → 1-to-1 SimpleX contact request
7. **WebRTC** → PX Tunnel provides TURN for voice/video

### Premium Features

| Feature | Free | Premium |
|---------|------|---------|
| Tags | 1 | Up to 5 |
| Geo filter | Global only | US/EU/RU/CN/JP/BR/IN |
| Queue priority | Normal | High |
| Multi-group | No | Yes |

### Group Management

```go
type WaitingPool map[string][]string  // groupKey -> []userID

func (a *PXRouletteApp) computeGroupKey(session *UserSession) string {
    tag := session.Tags[0]
    lang := session.Lang
    geo := session.Geo
    if geo == "" { geo = "global" }
    return fmt.Sprintf("roulette:#%s:%s:%s", tag, lang, geo)
}

func (a *PXRouletteApp) joinGroup(userID string) {
    key := a.computeGroupKey(a.activeUsers[userID])
    a.waitingPool[key] = append(a.waitingPool[key], userID)
    
    // Notify SimpleX bot to add user to group
    a.simplexClient.AddToGroup(userID, key)
}

func (a *PXRouletteApp) findMatch(userID string) string {
    key := a.computeGroupKey(a.activeUsers[userID])
    waiting := a.waitingPool[key]
    
    // Filter out self
    candidates := filter(waiting, func(id string) bool { return id != userID })
    if len(candidates) == 0 { return "" }
    
    // Random selection
    return candidates[rand.Intn(len(candidates))]
}
```

### Anti-DDoS Properties

- **No central server** - matching happens in SimpleX groups
- **Competitors can't DDoS** - no single endpoint to flood
- **Rate limited** by SimpleX protocol
- **Ephemeral groups** - created on-demand, cleaned up when empty

### SimpleX Integration

```go
type SimpleXClient struct {
    baseURL string
    httpClient *http.Client
}

func (c *SimpleXClient) AddToGroup(userID, groupKey string) error {
    // Send to SimpleX bot endpoint
    req := map[string]any{
        "action": "invite_to_group",
        "user_id": userID,
        "group": groupKey,
    }
    _, err := c.post("/api/v1/group", req)
    return err
}

func (c *SimpleXClient) CreateDirectInvite(from, to string) (string, error) {
    // Create 1-to-1 contact request
    req := map[string]any{
        "action": "create_contact",
        "from": from,
        "to": to,
    }
    resp, err := c.post("/api/v1/contact", req)
    if err != nil { return "", err }
    return resp["invite_link"].(string), nil
}
```