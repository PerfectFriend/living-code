# RadioArmageddonFM Backup Project Reference

## Location

`/run/media/thomas/F2DB-14E5/Backup/Projects/RadioArmageddonFM/`

## Key Files

| File | Lines | Purpose |
|------|-------|---------|
| `dj_pipeline.py` | ~400 | DJ: playlist building, ffmpeg stream :8090, mastering chain (highpass→gate→EQ→loudnorm→compand→limiter) |
| `radio_gen.py` | ~500 | Music generation orchestration (ACE-Step, MusicGen, procedural) |
| `radio_automation.py` | ~600 | Full automation: scheduling, content generation, mixing |
| `procedural_music.py` | ~300 | Zero-dep FM/additive/noise/supersaw synthesis (ported to skill as `scripts/procedural_music.py`) |
| `musicgen_directml.py` | ~250 | MusicGen on AMD 780M via DirectML |
| `news_scraper_production.py` | ~400 | 287 RSS feeds, hourly scraping, TTS-ready output |
| `evolution_runner.py` | ~500 | Evolutionary graph for content optimization |
| `audio_stitcher.py` | ~300 | Crossfade, hourly block assembly |
| `mubert_client.py` | ~150 | Mubert Render API client (paid fallback) |
| `config.yaml` | ~100 | Presets, schedules, paths, station config |
| `scheduler/` | — | Cron-like scheduler for hourly blocks |
| `streamer/` | — | HTTP streaming server (Icecast-compatible) |
| `scraper/` | — | News/content scrapers |
| `scripts/` | — | CLI entry points |
| `voice_samples/` | — | Reference audio for TTS voice cloning |

## Config.yaml Structure

```yaml
stations:
  liberty-voice-ru:
    name: "Голос Свободы"
    type: "mixed"
    lang: "ru"
    schedule: "24/7"
  liberty-voice-en:
    name: "Liberty Voice"
    type: "mixed"
    lang: "en"
    schedule: "24/7"
  torquemada-monitor:
    name: "Torquemada Monitor"
    type: "news"
    lang: "ru"
    schedule: "hourly"

generation:
  music:
    engines: ["acestep", "musicgen", "procedural"]
    fallback_order: ["acestep", "musicgen", "procedural"]
    block_duration: 3600  # 1 hour
    crossfade_ms: 500
  
  voice:
    tts_engine: "qwen3-tts"
    models:
      - "Qwen3-TTS-12Hz-0.6B-Base"  # CPU production
      - "Qwen3-TTS-12Hz-1.7B-Base"  # GPU (broken on DML)
    voice_profiles:
      king: "royal_decree"
      torquemada: "urgent_news"
      steward: "calm_analysis"
    styles:
      news: ["breaking", "morning", "evening", "sports", "weather", "economics", "tech", "culture"]
      ads: ["standard", "premium", "urgent", "local_business"]
      jingles: ["morning", "traffic", "holidays", "funny", "station_id", "evening", "night"]

schedule:
  night_batch: "0 20 * * *"      # 20:00 - full generation
  day_news: "*/15 7-19 * * *"    # Every 15 min 07:00-20:00 - breaking news only

streaming:
  port: 8090
  format: "mp3"
  bitrate: 128k
  buffer_seconds: 5
  mastering_chain:
    - highpass: 80Hz
    - gate: threshold=-40dB
    - eq: "bass=2,treble=1"
    - loudnorm: I=-14 LUFS
    - compand: threshold=-20dB,ratio=4:1
    - limiter: ceiling=-1dB

paths:
  cache: "./cache"
  music: "./cache/music"
  news: "./cache/news"
  ads: "./cache/ads"
  jingles: "./cache/jingles"
  output: "./radio_output"
  logs: "./logs"
```

## ACE-Step Integration Details

### Working Path (Gradio UI only)
- URL: `http://127.0.0.1:7860`
- Mode: Custom → Text2Music
- Required params: `shift=3.0`, `steps=8`, `cfg=7.0`, `thinking=ON`
- Output: FLAC in `gradio_outputs/`
- Manual step: Move to `cache/music/<style>/<lang>/`

### Broken Paths
- CLI (`python cli.py -c config.toml`) — transformers version deadlock
- 4.48.3: Works for Gradio, lacks `layer_type_validation`
- 4.50+: Has validation, imports FSDP → `ModuleNotFoundError: torch._C._distributed_c10d`

### GPU Tier for 16GB UMA (Beelink SER9)
- **Tier 5** (12-16GB)
- `max_batch_size_with_lm`: 4
- `max_duration_with_lm`: 480s (8 min)
- `available_lm_models`: 0.6B, 1.7B
- `recommended_lm_model`: 1.7B
- `offload_to_cpu_default`: true
- `quantization_default`: true (INT8)

## Qwen3-TTS Integration

### Production Path: CPU 0.6B Base
```bash
# Model: Qwen3-TTS-12Hz-0.6B-Base (~3 GB fp32 RAM)
# Load time: ~7-8s
# Synthesis: ~17-20s per phrase (24000 Hz WAV, mono)
# Script: scripts/gpu_tts_test_cpu.py (via gpu_tts_cli.py)
```

### Broken: GPU 1.7B on DirectML
- Segfault on `.to(dml)` 
- Even empty forward fails
- RAM requirement ~7.6 GB fp32 exceeds available

### Day Mode Cron (Verified Working)
- Schedule: `*/15 7-19 * * *`
- Script: `scripts/day_breaking_news.py`
- Generates 1-2 breaking news per run
- Skips category if cache >=5 files
- Each TTS run = separate subprocess (memory cleanup)

## Mastering Chain (ffmpeg)

```bash
ffmpeg -i input.wav \
  -af "highpass=f=80, \
       agate=threshold=-40dB, \
       equalizer=f=100:width_type=h:width=200:g=2, \
       equalizer=f=10000:width_type=h:width=2000:g=1, \
       loudnorm=I=-14:TP=-1:LRA=11, \
       compand=attacks=0:decays=0.5:points=-80/-80|-20/-14|0/-1, \
       alimiter=limit=0.89" \
  -c:a libmp3lame -b:a 128k output.mp3
```

## Evolution Runner

- Graph-based content evolution
- Nodes: content generators, filters, quality scorers
- Pulse: hourly fitness evaluation
- Selection: top 20% survive, mutate, crossover
- Integration: feeds DJ pipeline with evolved presets

## Usage in PX Radio App

1. **Port procedural_music.py** → Go (or call Python subprocess)
2. **Wrap news_scraper_production.py** → Go scheduler job
3. **Integrate DJ pipeline** → Go HTTP streaming handler
4. **Use ACE-Step via Gradio** → Manual/cron-triggered generation
5. **Use Qwen3-TTS CPU** → Subprocess for voice content
6. **Config from config.yaml** → AppInstallation.Config

## Related Skills

- `mlops/master-fm-radio` — Full Master-FM automation
- `mlops/radio_music_pipeline` — Music generation patterns
- `mlops/qwen3-tts-directml` — Qwen3-TTS on AMD iGPU
- `devops/paranoidx-app-development` — App structure patterns