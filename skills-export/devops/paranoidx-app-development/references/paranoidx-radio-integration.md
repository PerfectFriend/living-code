# ParanoidX Radio Integration Reference

## Existing Radio Infrastructure in ParanoidX

Located at `/home/thomas/audit/ParanoidX/internal/radio/` and mirrored on backup drive at `/run/media/thomas/F2DB-14E5/Backup/Projects/RadioArmageddonFM/`.

### Core Packages (Go)

| File | Purpose |
|------|---------|
| `radio.go` | RadioStation, RadioService — stations, playlists, JSON/SQLite persistence, default stations (Liberty Voice EN/RU/ES, Torquemada Monitor, Steward AI) |
| `scheduler.go` | HourlyBlockScheduler — time-based presets (morning/day/evening/night), track queues, crossfade, ducking under voice |
| `streaming.go` | HTTP streaming endpoints (HLS, progressive MP3), range requests, Icecast-compatible |
| `announce.go` | AnnouncementStore — priority queue (Low/Normal/High/Urgent), announcers (King/Torquemada/Steward), paid ads support |
| `aigen.go` | AIContentGenerator — news bulletins, ads, king decrees, station fill via LLM |
| `probe.go` | Health checks, station metadata |
| `offline.go` | Offline playlist generation |
| `acestep/` | ACE-Step client for AI music generation (gospel ads, tragic news, royal decrees, ambient music) |

### Default Stations (seeded on first run)

```go
// liberty-voice-en — "Liberty Voice" (mixed, EN)
// liberty-voice-ru — "Голос Свободы" (mixed, RU)
// liberty-voice-es — "Voz de la Libertad" (mixed, ES)
// torquemada-monitor — "Torquemada Monitor" (news, RU)
// steward-ai — "Steward AI Broadcast" (talk, EN)
```

### RadioArmageddonFM Backup Project (Python)

Full production pipeline at `/run/media/thomas/F2DB-14E5/Backup/Projects/RadioArmageddonFM/`:
- `dj_pipeline.py` — DJ: playlist building, ffmpeg stream :8090, mastering chain
- `radio_gen.py` / `radio_automation.py` — Generation + scheduling
- `procedural_music.py` — Zero-dep FM/additive/noise synthesis (in skill as `scripts/procedural_music.py`)
- `musicgen_directml.py` — MusicGen on AMD 780M via DirectML
- `news_scraper_production.py` — 287 RSS feeds, hourly
- `evolution_runner.py` — Evolutionary graph for content
- `audio_stitcher.py` — Crossfade, hourly blocks
- `mubert_client.py` — Mubert Render API (paid fallback)
- `config.yaml` — Presets, schedules, paths

### Integration Points for PX Radio App

1. **Reuse Go radio package** — `internal/radio` already has Station, Scheduler, Streaming, Announcements
2. **ACE-Step for music** — Gradio UI at :7860 is only working path on Windows/ROCm; CLI blocked by transformers version deadlock
3. **Qwen3-TTS 0.6B CPU** — Production TTS path (GPU 1.7B segfaults on `.to(dml)`)
4. **Procedural fallback** — `procedural_music.py` works instantly on CPU, no deps
5. **Scheduler cron** — Night batch (20:00), day breaking news (*/15 7-19)
6. **DJ stream** — ffmpeg mastering chain: highpass → gate → EQ → loudnorm → compand → limiter

### PX Radio App Structure (following appstore pattern)

```
internal/apps/px-radio/
├── px_radio.go          # Main app: lifecycle, HTTP API, embedded UI
├── stations/            # Station configs (JSON)
├── playlists/           # Generated playlists
├── cache/               # Audio cache (music, news, ads, jingles)
└── static/              # Web UI assets
```

### Key Differences from RadioArmageddonFM

| RadioArmageddonFM | PX Radio (ParanoidX) |
|-------------------|----------------------|
| Python monolith | Go app + Python workers |
| Single process | App isolation via AppStore |
| Direct file access | Config via `AppInstallation` |
| Manual cron | Hermes cron jobs |
| Windows/ROCm focus | Linux/Vulkan (Beelink SER9) |

### Implementation Notes

- **No Docker** — Integrate libraries directly (per user mandate)
- **Resource cleanup** — Context cancellation, HTTP server shutdown, file handles
- **Heavy comments** — Code must be self-documenting for future maintenance
- **Genius/beautiful code** — Well-structured, not just functional
- **Telegram reports** — Every 20 steps to topic 252 (chat_id -1004431090317:252)
- **Flash drive push** — `/run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/px-transport.git`

### Related Skills

- `mlops/master-fm-radio` — Full Master-FM automation (cron, DJ, TTS, ACE-Step)
- `mlops/local-ai-stack` — Local models on AMD iGPU shared RAM
- `mlops/qwen3-tts-directml` — Qwen3-TTS on AMD iGPU via torch-directml
- `devops/px-node-operations` — PX Node stack operations