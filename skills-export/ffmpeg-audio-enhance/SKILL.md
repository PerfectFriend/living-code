---
name: ffmpeg-audio-enhance
description: Improve voice audio with ffmpeg filters for clearer MP3.
version: 1.0.0
author: Кафедральная код-машина
license: MIT
metadata:
  hermes:
    tags: [ffmpeg, audio, enhancement, voice, mp3]
    related_skills: [voice-message-to-master, tts-voice-cloning]
---

# FFmpeg Audio Enhancement

## When to Use
Use this skill whenever you need to improve the quality of a voice recording (OGG, WAV, MP3) before sending it as a voice message, using for TTS reference, or archiving. Applies high-pass/low-pass filtering to remove rumble and hiss, and loudness normalization to consistent volume. Always listen critically with headphones to verify the enhancement suits the voice content.

## Pipeline
1. **Input**: any audio file ffmpeg can read (ogg, wav, mp3, etc.)
2. **Apply filters**:
   - `highpass=f=200`: remove low-frequency rumble (<200 Hz)
   - `lowpass=f=3000`: remove high-frequency hiss (>3 kHz) – adjust for voice clarity
   - `loudnorm=I=-16:TP=-1.5:LRA=11`: EBU R128 loudness normalization (integrated -16 LUFS, true peak -1.5 dB, LRA 11)
3. **Encode** to desired output format (e.g., libmp3lame 320k mono) or keep as WAV for further processing.
4. **Output**: enhanced audio file.

## Example Command
```bash
ffmpeg -i input.ogg -af "highpass=f=200, lowpass=f=3000, loudnorm=I=-16:TP=-1.5:LRA=11" -b:a 320k output.mp3
```
- For preserving original sample rate (keep as is) or resample if needed: add `-ar 48000` before `-b:a`.
- For stereo voice? Use stereo filters or adjust channels.

## Pitfalls
- **Over-filtering**: setting lowpass too low (<3000 Hz) can make voice muffled; adjust based on content.
- **Clipping**: loudnorm prevents true peak overshoot; ensure TP not too high.
- **Short clips**: <1 second may cause loudnorm to fail; ensure sufficient length.
- **Background music**: filters affect music; consider splitting voice/music if needed.

## Verification
- Play output and compare to input; voice should be clearer, volume consistent.
- Use `ffprobe -show_streams output.mp3` to verify bitrate, sample rate, channels.

## References
- See `references/ffmpeg-audio-enhance-filters.md` for detailed filter explanations and alternate presets.