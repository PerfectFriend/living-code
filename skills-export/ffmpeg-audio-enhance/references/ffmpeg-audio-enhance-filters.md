# FFmpeg Audio Enhancement Filters Reference

## Core Filters for Voice Enhancement

### Highpass Filter
Removes low-frequency rumble, microphone handling noise, wind, plosives.
```
highpass=f=200
```
- Default frequency: 200 Hz (removes rumble below this)
- For very rumble-prone recordings: increase to 250-300 Hz
- For preserving bass in voice: decrease to 150-180 Hz (careful with rumble)

### Lowpass Filter
Removes high-frequency hiss, sibilance excess, electrical noise.
```
lowpass=f=3000
```
- Default frequency: 3000 Hz (removes hiss above this)
- For brighter, more present voice: increase to 4000-5000 Hz
- For reducing harsh sibilance: decrease to 2500-2800 Hz

### Loudness Normalization (EBU R128)
Ensures consistent perceived volume without clipping.
```
loudnorm=I=-16:TP=-1.5:LRA=11
```
- I=-16 LUFS: Target integrated loudness (broadcast/podcast standard)
- TP=-1.5 dB: Maximum true peak (prevents clipping, allows some headroom)
- LRA=11 LU: Loudness range (preserves dynamics, avoids over-compression)

## Alternate Presets

### For Noisy Environments (strong noise reduction)
```
highpass=f=250, lowpass=f=2800, loudnorm=I=-18:TP=-2:LRA=8
```
- More aggressive filtering for noisy backgrounds
- Slightly quieter output with narrower dynamic range

### For Warm, Intimate Voice (preserve low mids)
```
highpass=f=150, lowpass=f=3500, loudnorm=I=-16:TP=-1:LRA=12
```
- Preserves more low-end warmth
- Allows slightly more high-frequency detail
- Less aggressive loudness normalization for natural dynamics

### For Maximum Clarity (spoken word, podcasts)
```
highpass=f=180, lowpass=f=3200, loudnorm=I=-16:TP=-1.5:LRA=10, equalizer=f=1000:width_type=h:width=200:g=3
```
- Adds gentle 1kHz boost for presence and intelligibility
- Slightly tighter dynamic range for consistent delivery

### For Archival/HQ Preservation (minimal processing)
```
loudnorm=I=-20:TP=-2:LRA=15
```
- Only loudness normalization to -20 LUFS (quieter, more dynamic)
- No filtering to preserve original frequency content
- Suitable for high-quality source recordings

## Filter Chaining Notes

Order matters in filter chains:
1. **Filtering first** (highpass/lowpass) → removes unwanted frequencies before processing
2. **Loudness normalization** → works on cleaned signal
3. **Additional EQ/compression** → after normalization if needed

Example with extra processing:
```
ffmpeg -i input.wav -af "highpass=f=200,lowpass=f=3000,loudnorm=I=-16:TP=-1.5:LRA=11,equalizer=f=1200:width_type=h:width=150:g=2" -b:a 320k output.mp3
```

## Sample Rate Considerations

Voice recordings often work well at:
- **48000 Hz**: High quality, good for music/voice mix
- **44100 Hz**: Standard CD quality, compatible everywhere
- **32000 Hz**: Good balance for voice-only, reduces file size
- **24000 Hz**: Acceptable for voice, significant size reduction

To resample while processing:
```
ffmpeg -i input.ogg -af "highpass=f=200,lowpass=f=3000,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 44100 -b:a 192k output.mp3
```

## Verification Commands

Check audio properties:
```bash
ffprobe -show_streams -select_streams a:0 output.mp3
ffprobe -show_entries stream=codec_name,sample_rate,channels,bit_rate -of csv=p=0 output.mp3
```

Listen critically with headphones:
- Voice should be clear and present
- No pumping or breathing artifacts from over-compression
- Consistent volume throughout
- No clipping or distortion on loud consonants (p, t, k, s, sh)

## Troubleshooting

### "Invalid argument" errors
- Check filter syntax: commas between filters, no spaces inside filter arguments
- Ensure ffmpeg version supports filters (libmp3lame should be present)

### Low output volume
- loudnorm target may be too conservative; try I=-14 for louder output
- Check if input signal is very quiet to begin with

### Muffled sound
- lowpass frequency set too low; increase to 3500-4000 Hz
- Consider reducing highpass if voice lacks body

### Harsh/ssss sounds
- lowpass frequency may be too high; decrease to 2500-2800 Hz
- Consider adding a de-esser effect if available