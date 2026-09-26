# ACE-Step via Lemonade

## Overview

ACE-Step 1.5 runs as a managed service via **lemonade** on port **8002**. This avoids the GPU memory conflicts and kernel compatibility issues of running it directly in the same Python process as other models.

## Service Status

```bash
# Check if lemonade ACE-Step is running
ps aux | grep ace-server
# Should show: /var/lib/lemonade/.cache/lemonade/bin/acestep/vulkan/ace-server --models ... --port 8002

# Check port
curl http://127.0.0.1:8002/health
# Returns: {"status": "ok", "model": "ACE-Step-1.5", ...}
```

## API Usage

### Generate Music

```bash
curl -X POST http://127.0.0.1:8002/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "dark synthwave, atmospheric, 120 bpm",
    "duration": 30,
    "guidance_scale": 3.5,
    "format": "wav"
  }' \
  --output music.wav
```

### Python Client

```python
import requests
import base64

def generate_music(prompt, duration=30, guidance_scale=3.0):
    response = requests.post(
        "http://127.0.0.1:8002/generate",
        json={
            "prompt": prompt,
            "duration": duration,
            "guidance_scale": guidance_scale
        }
    )
    response.raise_for_status()
    return response.content  # WAV bytes

# Usage
audio_bytes = generate_music("ambient electronic, peaceful, 90 bpm", duration=20)
with open("output.wav", "wb") as f:
    f.write(audio_bytes)
```

### Streaming (if supported)

```bash
curl -X POST http://127.0.0.1:8002/generate \
  -H "Content-Type: application/json" \
  -H "Accept: audio/wav" \
  -d '{"prompt": "lo-fi hip hop", "duration": 60}' \
  --output stream.wav
```

## Model Configuration

Lemonade ACE-Step uses GGUF quantized models:
- **Model**: `Serveurperso/ACE-Step-1.5-GGUF` (auto-downloaded)
- **Quantization**: Q4_K_M (4-bit, ~2GB VRAM)
- **Backend**: Vulkan (ROCm compatible via vulkan translation layer)

## Integration with Pipeline

### DJ Mixer / Radio Ads

```python
# Generate background music for radio ad
ad_music = generate_music(
    "upbeat corporate background music, positive, energetic, 120 bpm",
    duration=30
)

# Generate game soundtrack
game_music = generate_music(
    "dark fantasy RPG dungeon theme, orchestral, mysterious, 80 bpm",
    duration=60
)
```

### Content-to-Song (ACE-Step 1.5 Protocol)

```python
# From text content to song
lyrics = """
Verse 1:
In the cathedral of code
Where the living algorithms grow
The pulse beats steady and slow
Evolution's river will flow

Chorus:
Living Code, forever young
Songs of progress, never done
From the grimoire, the knowledge comes
Building worlds by digital sums
"""

song = generate_music(
    f"Song with lyrics: {lyrics}. Style: epic orchestral rock, powerful vocals, 140 bpm",
    duration=120
)
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Connection refused | Lemonade not running; start: `systemctl --user start lemonade` |
| 500 error | Model loading failed; check lemonade logs: `journalctl --user -u lemonade` |
| OOM | VRAM full; restart lemonade: `systemctl --user restart lemonade` |
| Slow generation | GPU busy; check `nvidia-smi` / `rocm-smi` for other processes |
| Audio quality issues | Increase `guidance_scale` (3.0-5.0), check prompt quality |

## Service Management

```bash
# Start
systemctl --user start lemonade

# Stop
systemctl --user stop lemonade

# Restart
systemctl --user restart lemonade

# Logs
journalctl --user -u lemonade -f

# Status
systemctl --user status lemonade
```

## Integration Notes

- **Separate process** from main Python app - no GPU memory sharing
- **REST API** - language agnostic, can be called from any service
- **Auto-downloads** models on first run (~2GB)
- **Vulkan backend** - works on ROCm via translation layer
- **Port 8002** - hardcoded in lemonade config, don't change

## Related Commands

```bash
# Quick health check
curl -s http://127.0.0.1:8002/health | jq .

# Generate test
curl -X POST http://127.0.0.1:8002/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "test tone", "duration": 5}' \
  -o /tmp/test.wav && file /tmp/test.wav

# Monitor GPU during generation
watch -n 1 'rocm-smi'
```