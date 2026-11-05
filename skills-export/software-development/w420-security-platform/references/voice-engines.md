# Voice engines (TTS/STT) for W420

Server: `~/.w420/tts-server/.venv/bin/python -m w420_tts --port 8420` (FastAPI on 127.0.0.1:8420). All endpoints except `/health` require header `X-W420-Token` (token in `~/.w420/tts.env`, chmod 600, never in chat/logs/git).

## Engine selection
`~/.w420/tts.json` → `tts_engine`: `espeak` (prod default, zero-config), `auto`, `vibevoice` (optional). STT is faster-whisper on all engines.

## Verification after ANY engine change
Restart the server, then with real curl:
- `GET /health` → `engine` field must show the expected engine.
- `POST /speak` with the token → HTTP 200 + WAV bytes (non-trivial size).
Never claim TTS works without both responses.

## VibeVoice verdict (resource rule)
`VibeVoice-Realtime-0.5B` (~2 GB model, cached `.pt` prompt, `weights_only=False` needed for the trusted Microsoft artifact):
- On a CPU-only host with ~4 GB free RAM it OOM-kills even in `torch.bfloat16` — do not retry fp32 (worse) and do not spend a session forcing it.
- Enable only with ≥8 GB free RAM or a GPU, or via the GGUF q4_k build (~699 MB). Until then prod stays `espeak-ng`.
- If it is ever enabled: generation on CPU is slow (hundreds of ms+); keep the espeak fallback in `auto` mode so a crash never breaks `/speak`.

## Out-of-the-box rule
TTS/STT must work with zero extra setup ("no dance"): default config must be espeak + faster-whisper, server startable with the one-liner above, and the Rust side must treat the voice server as optional (UI shows the server state, never blocks on it).
