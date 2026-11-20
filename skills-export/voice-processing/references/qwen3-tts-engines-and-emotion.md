# Qwen3-TTS: which engine does what (decision table)

Rule of thumb: **stress + voice clone → voicy GGUF (Vulkan). Emotion/voice design via natural language → PyTorch qwen-tts only.** The GGUF path has no `instruct` parameter — do not look for one.

| Task | Engine | How | Verified notes |
|---|---|---|---|
| Russian speech, correct stress marks | voicy + `sknyazev/qwen3-tts-12hz-1.7b-ru-stress-gguf` (q5_k) | `voicy serve` + `voicy say --voice <clone>`; RUAccent marks applied inside voicy | Vulkan on Radeon 780M, `stress_marks:true` in `/health`. Feed RAW text |
| Clone a specific voice (e.g. Master) + stress | same GGUF via `voicy add-voice ref.wav <name>` | reference sample best 8–14 s | clone quality tracks reference length/quality; 27 s sample gets a warning |
| Emotion / tone control ("злой", "весёлый"…) | PyTorch `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` | `generate_voice_design(text, instruct="<RU timbre+emotion>", language="Russian")` | `instruct` is THE emotion channel per upstream docs; CustomVoice uses fixed speaker names + instruct |
| Same but with one of 9 premium voices | PyTorch `Qwen3-TTS-12Hz-1.7B-CustomVoice` | `generate_custom_voice(text, speaker=..., instruct=...)` | speakers: aiden, dylan, eric, ono_anna, ryan, serena, sohee, uncle_fu, vivian |

## Loading pitfalls (CPU box, ~6 GB allocatable RAM)

- **dtype=torch.bfloat16, never float32** — fp32 weights for 1.7B ≈ 7 GB and the cgroup OOM-killer fires (exit 137); bf16 ≈ 3.5 GB and runs ~8–12 s per short Russian line on CPU.
- torch/torchaudio must come from the **CPU index** (`--index-url https://download.pytorch.org/whl/cpu`); PyPI-default torchaudio needs CUDA libs and dies with `libcudart` errors on a CPU-only torch.
- transformers pin: RUAccent needs ≥4.5x (`BertTokenizerFast.model` crash on 4.40.x); VibeVoice needs 4.51.x (5.x breaks it). Check which venv you are in before installing.
- GGUF talker+predictor are NOT plain `llama-tts -m/-mm` inputs (predictor is a codec predictor, and the LoRA is safetensors) — "no mmproj provided" means you are using the wrong binary/format; use voicy's own native engine instead.

## Stress-mark conventions — never mix

- ruaccent-python: `+` BEFORE the stressed vowel.
- `sknyazev/*-ru-stress-gguf` checkpoints: U+0301 combining acute AFTER the vowel (`сто́ит`). Convert `+`→U+0301 after the preceding vowel (`_plus_to_acute_marks` in `w420_tts/server.py`).
- The BASE (non-stress) Qwen3-TTS does not understand the mark and mangles the word containing it — do not feed marked text to the base model.
- With voicy: feed raw text, it marks internally.

## Text shaping for natural prosody (voicy ADR 0003/0012)

- One breath per synthesis call; join short sentences, cut long ones at clause boundaries.
- Commas inside a key phrase = audible stop; remove them (use dashes/pauses).
- Punctuation (`!`, `…`, caps) IS read as prosody — use it for emphasis instead of speed handles.
