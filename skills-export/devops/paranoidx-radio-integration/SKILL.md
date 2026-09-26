---
name: paranoidx-radio-integration
description: Use when integrating radio infra into PX Radio app.
version: "1.0.0"
author: "Hermes Agent"
license: "MIT"
metadata:
  hermes:
    tags: ["radio", "streaming", "scheduling", "ai-generation", "acestep", "paranoidx"]
    related_skills: ["paranoidx-app-development", "mlops/radio-music-pipeline", "mlops/master-fm-radio"]
---

## When to Use

Use this skill when building the PX Radio app by integrating ParanoidX's existing radio infrastructure (stations, scheduler, streaming, AI content generation, ACE-Step music generation).

# ParanoidX Radio Infrastructure Integration

## Existing Radio Components (in `internal/radio/`)

| File | Purpose | Key Types/Functions |
|------|---------|---------------------|
| `radio.go` | Core station management | `RadioService`, `RadioStation`, `StationType`, `Lang` |
| `streaming.go` | Playlist building, track management | `PlaylistBuilder`, `Track`, `TrackKind`, `NewPlaylistBuilder` |
| `scheduler.go` | Time-slot scheduling, vibes | `Scheduler`, `EnhancedScheduler`, `TimeSlot`, `ContentScheduleEntry` |
| `stream_server.go` | HTTP audio streaming (added) | `StreamServer`, `StationStream`, `NewStreamServer` |
| `announce.go` | Announcements, paid/free | `AnnouncementStore`, `Announcement` |
| `acestep/client.go` | ACE-Step music generation | `Client`, `Generator`, `Style`, `Generate()` |
| `acestep/generator.go` | High-level generation API | `Generator`, `GenerateMusic()` |
| `aigen.go` | AI content (news/ads/decrees) | `AIContentGenerator`, `GenerateNewsBulletin()` |

## Integration Pattern

### 1. PXRadioApp Wraps Radio Components

```go
type PXRadioApp struct {
    radioService  *radio.RadioService
    scheduler     *radio.Scheduler
    enhScheduler  *radio.EnhancedScheduler
    streamServer  *radio.StreamServer
    aiGen         *radio.AIContentGenerator
    aceClient     *acestep.Client
}
```

### 2. Lifecycle Management

```go
func (a *PXRadioApp) Start() error {
    a.scheduler.Start()
    go a.enhScheduler.Start()
    go a.streamServer.Start(a.ctx)
}

func (a *PXRadioApp) Stop() error {
    a.cancel()
    a.scheduler.Stop()
    a.enhScheduler.Stop()
    a.streamServer.Stop()
}
```

### 3. Station Management API

```go
stations := a.radioService.List()
s := a.radioService.Get(id)
a.radioService.Save(&radio.RadioStation{...})
a.radioService.Delete(id)  // cascades to store + filesystem
```

### 4. Streaming Integration

```go
streamServer := radio.NewStreamServer(radioService, config.Port+1, config.StreamBitrate)
listeners := a.streamServer.GetStationListeners(stationID)
isLive := a.streamServer.IsStationLive(stationID)
```

### 5. AI Content Generation

```go
text, _ := a.aiGen.GenerateNewsBulletin("silver standard update")
text, _ := a.aiGen.GenerateAdvertisement("Liberty Island Silver Coins")
text, _ := a.aiGen.GenerateKingDecree("new trading hours")
segments, _ := a.aiGen.GenerateStationFill(stationID, 300)
```

### 6. ACE-Step Music Generation

```go
if a.aceClient != nil {
    style := acestep.Style(req.Topic)
    resp, _ := a.aceClient.Generate(req.Topic, style, req.Duration)
} else if a.config.ProceduralFallback {
    result, _ = generateProceduralMusic(req.Topic, req.Duration)
}
```

### 7. Scheduler Integration

```go
slot := a.scheduler.CurrentSlot()
ratio := a.scheduler.AdRatio()
vibe := a.scheduler.Vibe()
entries := a.enhScheduler.List()
a.enhScheduler.Add(entry)
```

## Default Stations

| ID | Name | Type | Lang | Description |
|----|------|------|------|-------------|
| `liberty-voice-en` | Liberty Voice EN | talk | en | English talk radio |
| `liberty-voice-ru` | Liberty Voice RU | talk | ru | Русское ток-шоу |
| `liberty-voice-es` | Liberty Voice ES | talk | es | Radio hablado español |

## Web UI Endpoints

| Route | Description |
|-------|-------------|
| `/radio/` | Embedded frontend |
| `/api/radio/stations` | CRUD stations |
| `/api/radio/playlist?station_id=X` | Current playlist |
| `/api/radio/schedule` | Scheduled content |
| `/api/radio/generate` | AI/ACE content generation |
| `/api/radio/stream` | Stream info |
| `/api/radio/status` | App status |

## Resource Cleanup

- StreamServer: HTTP server shutdown + listener cleanup
- Schedulers: Ticker stops via context cancellation
- RadioService: JSON persistence on changes
- ACE cache: `filepath.Join(dataDir, "ace_cache")`