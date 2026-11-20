---
name: radio-jingle-production
description: Use when making Radio ArmageddonFM jingles or voice ads.
category: creative
---

# Radio Jingle Production

## When to Use
User asks for a jingle / station ID / voice ad for Radio ArmageddonFM (or reviews one). Covers: emotional TTS voice, ACE-Step music bed, SFX, mixing, Telegram delivery.

## Always-on user spec (do not relitigate per jingle)
- Music bed is **2× longer than the voice text** (total jingle T = 2 × voice duration).
- **Sound effects BEFORE the text and AFTER the text**, locked to the same BPM grid as the bed — one rhythm, not a cacophony.
- Music must be clearly audible — duck it only softly under the voice (sidechain ratio ≈3, ≈ −4 dB), never bury it.
- Voice must carry a REAL emotion, not a flat read.
- **Read the engine's own documentation before experimenting** — user rejects blind trial-and-error; every TTS/music engine here has docs (voicy ADR/, Qwen3-TTS README, ACE-Step 1.5 guide) that answer "how do I do X" — consult them first.
- Voice must stay clearly audible in the final mix — verify by signal levels, not by ear (see Pitfalls: buried voice).

## Procedure (working scripts live in ~/RadioArmageddonFM, committed there)
1. **Voice with emotion** — `vd_voice.py <angry|cheerful|calm|hype>` → `/tmp/vd_voice/<emo>_voice.wav`:
   slogan split into short one-breath lines (no internal commas), each line synthesized separately via Qwen3-TTS **VoiceDesign + Russian `instruct`** (bf16 on CPU; see `voice-processing` rules), lines concatenated with pauses. Single long strings get truncated mid-word — never synthesize the whole slogan as one chunk.
2. **Music bed** — `radio_gen.ace_step_generate(prompt, round(T), out, seed=..., bpm=...)` against ACE-Step on totomoto. Endpoint is `ACE_STEP_URL` in `radio_gen.py` (env override) — never hardcode the IP in skills/scripts. Prompt per emotion ends with `loud, punchy, full mix radio jingle, instrumental`; pass matching `bpm`. If the TTS voice fails or sounds wrong, **generate the vocal inside ACE-Step 1.5 itself** (lyrics + structure/vocal tags, see `references/ace-step-1.5-api.md`) instead of iterating the TTS engine.
3. **SFX on the bar** (`bar = 60/bpm*4` s): riser = 1 bar at t=0, impact = last bar. Synthesize with **numpy + soundfile**, not ffmpeg lavfi (see references/ffmpeg-audio-mixing.md).
4. **Mix** — `jingle_build.py <emo> <voice.wav> <out.mp3>`: bed atrim to T, voice adelay by 1 bar, `sidechaincompress` on the bed triggered by the voice, `amix` with the bed FIRST, `aresample=44100` on every branch, final `loudnorm=I=-14:TP=-1.5`, export mp3 192k + ogg (libopus).
5. **Deliver to Telegram topic 252** as a voice note: `~/.hermes/installs/tg-mtproto/venv/bin/python ~/Projects/TGSend/tg_send_file.py <ogg> "<caption>" -1004431090317 252` — see references/telegram-topic-delivery.md for slow-mode and session-lock pitfalls.

## Pitfalls (mechanism, not anecdote)
- ffmpeg filtergraph labels must not collide with stream specifiers — `[v]` means "video stream", so `[2:a]...[v]` fails with "Stream specifier matches no streams". Use labels like `[vox]`, `[bedd]`, `[aout]`.
- `adelay=0|0` is invalid — use `anull` for a pass-through branch.
- `amix=duration=first` stops at the SHORTEST input — list the longest (bed) first or the mix truncates.
- `aresample` every input to one rate BEFORE amix/sidechain, or binding fails.
- `sine=f=...t...` / `lowpass=f=...t...` do not evaluate `t` per sample — sweeps must go through `aevalsrc` or numpy, not filter options.
- VoiceDesign on CPU: dtype bf16 only (fp32 OOM-kills at ~7 GB); model load ~5 s, ~10 s per short line.
- ACE-Step bed byte-size can look identical across seeds — compare md5, not `ls -la`, when checking variety.
- **Buried voice reads as "music only":** raw VoiceDesign wavs sit near −21 dB mean while a loudnorm-ed bed sits near −15 dB, so after amix the voice ends ~6 dB under the music and the user hears pure music. Normalize the voice branch (loudnorm I≈−16 plus gain) and/or deepen the duck, then verify: `ffmpeg -ss <voice_start> -t <voice_dur> -i out.mp3 -af volumedetect -f null -` — voice-segment mean_volume must be within ~3 dB of the intro segment.
- **Local ASR gate on CPU is slow:** large faster-whisper models need >10 min for 22 s of audio and die on tool timeouts. Quick intelligibility check: downsample to 16 kHz mono (`ffmpeg -ac 1 -ar 16000`) and run the `tiny` model. In batch build loops disable the in-build ASR verify (NO_VERIFY=1) — an in-loop verify is what gets long build batches killed mid-run.
- ACE-Step `/health` returning 200 does not guarantee a generation succeeds — retry the single `/release_task` call once before considering any server restart.

## Support files
- `references/ffmpeg-audio-mixing.md` — filtergraph pitfalls + a known-good mix filter_complex template.
- `references/ace-step-1.5-api.md` — ACE-Step 1.5 `/release_task` contract: fields, lyrics structure/vocal tags, vocal_language, thinking=true for vocals, polling, audio download.
- `references/telegram-topic-delivery.md` — topic 252 slow mode, MTProto sender, voice-note defaults, session-lock fix.
- Related skills: `voice-processing` (TTS engines, voicy ops, stress marks), `radio_music_pipeline` (24/7 background beds), `ace-step-song-protocol` (ACE-Step content pipeline).
