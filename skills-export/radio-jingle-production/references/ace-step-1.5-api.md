# ACE-Step 1.5 API — contract that actually works (totomoto node)

Base URL: read `ACE_STEP_URL` from `~/RadioArmageddonFM/radio_gen.py` (env override), currently totomoto `:8002`. Never hardcode the IP.

## Endpoints
- `GET /health` → 200 when server is up (does NOT guarantee a generation will succeed).
- `GET /v1/models` → available DiT, e.g. `acestep/acestep-v15-turbo`.
- `GET /openapi.json` — **useless for /release_task** (schema is `{}`); the body is free-form, the table below is the real contract.
- `POST /release_task` (JSON body) → `{"data": {"task_id": ...}}`.
- `POST /query_result` body `{"task_id_list": "[\"<task_id>\"]"}` (JSON-encoded string) — poll until `item.status == 1` (0 queued/running, 2 failed); `item.result` is a JSON string like `[{"file": "/v1/audio?path=...", "status": 1}]`.
- `GET /v1/audio?path=<url-encoded>` → download the audio. `radio_gen._ace_step_generate_once()` already implements this whole loop — reuse it.

## Fields (snake_case or camelCase both accepted)
| Field | Meaning |
|---|---|
| `prompt` (alias `caption`) | style/instruments/emotion description |
| `lyrics` | lyric text + structure/vocal tags (see below) |
| `vocal_language` | e.g. `"ru"` for Russian; LM auto-detects from lyrics if omitted |
| `audio_duration` (alias `duration`) | seconds, 10–600; short 15–25 s works fine for jingles |
| `bpm` | 30–300; LM fills it if missing |
| `audio_format` | mp3/wav/opus… |
| `inference_steps` | turbo model: 8 recommended (1–20) |
| `batch_size`, `seed`, `use_random_seed` | batching/determinism |
| `thinking` | **true = route through the 5 Hz LM which plans vocal codes from lyrics — REQUIRED for intelligible vocals.** `false` = plain text2music and the vocal comes out weak/gibberish. |
| `use_format` | true = let the LM enhance/format caption+lyrics |

## Lyrics format (temporal script)
- Structure tags: `[Intro]`, `[Verse]`, `[Chorus]`, `[Bridge]`, `[Outro]`, `[Instrumental]`.
- Vocal-style tags inline: `[raspy vocal]`, `[raspy shouting vocal]`, `[whispered]`, `[powerful belting]`, `[spoken word]`, `[bright cheerful vocal]`.
- Keep lyric lines short, one breath per line, no internal commas inside a phrase.
- Caption (prompt) and lyrics must not contradict each other (e.g. caption says instrumental + lyrics have words = conflict).

## Emotion → tag mapping for Radio ArmageddonFM jingles
- angry → `[Chorus - raspy shouting vocal, aggressive]`, dark industrial, ~150 bpm
- cheerful → `[Chorus - bright cheerful vocal, joyful]`, funky house, ~124 bpm
- calm → `[Verse - soft calm spoken word vocal]`, downtempo, ~90 bpm
- hype → `[Chorus - powerful belting, explosive hype vocal]`, psytrance, ~148 bpm

Slogan lyrics template:
```
[Intro - instrumental riser, drums build]
[Chorus - <vocal tag>]
Радио Армагеддон ЭФ ЭМ!
Радио на все времена
для тех, кто сел покакать!
[Outro - instrumental hit and fade out]
```

Working wrapper: `~/RadioArmageddonFM/ace_jingle.py <emo> <out.mp3>`.
