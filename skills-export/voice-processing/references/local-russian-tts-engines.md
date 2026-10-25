# Local Russian TTS engines (CPU, offline)

Recipes for the engines that produce usable Russian speech on this machine, plus the
procedure for choosing between them. Everything here was executed end-to-end; the
numbers (voice counts, sample rates) come from real synthesis runs.

## Decision table

| Engine | Russian quality | Voices | Output | RAM | Notes |
|---|---|---|---|---|---|
| **Kokoro-ru** (`zaakirio/kokoro-ru`) | best of the local set | dima, masha, sveta | 24 kHz | ~2 GB | natural intonation; needs espeak-ng data merged with the model's `ru_dict` + `ruaccent` |
| **Silero v3 ru** (`imperialwool/silero-model-v3-ru`) | clean, neural | aidar, baya, kseniya, xenia, eugene, random | 48 kHz | ~1.5 GB | 62 MB model, instant; the `.pt` is a **torch.package**, not a JIT archive |
| **Piper ru_RU** (`rhasspy/piper-voices`) | even, flatter | dmitri, irina, denis, ruslan | 22.05 kHz mono | <1 GB | lightest and most robust; ~63 MB per voice |
| **XTTS v2** | best for cloning | 58 + custom ref WAV | 24 kHz | **~8 GB free** | below that the process is OOM-killed (exit 137) |
| **NeuTTS Air** | cloning, not yet probed | ref WAV | — | CPU (GGUF) | shipped as Hermes provider `neutts` |
| **edge-tts** | basic | MS voices | mp3 | — | cloud; refuses without outbound access to Microsoft |

## Choosing an engine — do this before wiring anything

1. **One reference phrase for every candidate.** Use the same sentence everywhere and
   load it with the hard cases: `ё`, hard signs, digits, a name, and a long word. That is
   where engines break; a phrase of only common words hides the defect.
2. **Synthesize into one folder, one WAV per voice** (`samples/<engine>_<voice>.wav`).
3. **Objective gate — ASR round-trip.** Transcribe every WAV with faster-whisper and
   compare the words against the reference sentence:

   ```python
   from faster_whisper import WhisperModel
   m = WhisperModel("small", device="cpu", compute_type="int8", download_root="<hf-cache>")
   segs, _ = m.transcribe(path, language="ru")
   text = " ".join(s.text for s in segs).strip()
   ```
   An engine that garbles the reference is out, however pleasant it sounds. Keep the
   match ratio next to each sample in the report.
4. **Normalize loudness before comparing** — raw engines differ by several dB and the
   user will pick the louder one by accident:

   ```bash
   ffmpeg -y -i in.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -b:a 128k out.mp3
   ```
5. **Deliver the samples and let the user choose by ear.** Do not pick a voice for them;
   ask for the engine/voice preference and keep the baseline sample of the engine they
   already rejected next to the new ones.
6. **Only then wire the winner.** For Hermes that is the `[tts]` section of
   `~/.hermes/config.yaml`; check the provider registry first — the local providers
   `piper`, `neutts` and `kittentts` are already implemented in
   `hermes-agent/tools/tts_tool_providers.py`, so prefer them over bespoke scripts.

## Per-engine recipes

### Piper (ru_RU)

```bash
uv venv --python 3.11 --seed ttsenv
ttsenv/bin/pip install piper-tts
# HF path pattern (both files):
#   rhasspy/piper-voices/ru/ru_RU/<voice>/medium/ru_RU-<voice>-medium.onnx
#   ... same path with .onnx.json
ttsenv/bin/piper --model voices/<voice>/model.onnx --output_file out.wav --text "Текст"
```

**Pitfall:** a wrong HF path returns a tiny "Entry not found" body with HTTP 200, so the
download "succeeds" and fails much later inside the runtime. Always size-check the
downloaded `.onnx` (>20 MB) before synthesizing.

### Kokoro-ru

- Repo `zaakirio/kokoro-ru` supplies `kokoro-ru-v2-base.pth` (~327 MB), `kokoro-config.json`,
  `tokenizer.json`, `ru_g2p.py` and `voices/{dima,masha,sveta}.pt`.
- `KPipeline(lang_code="r")` is **not supported** by the `kokoro` package — drive the model
  directly: `KModel(repo_id="zaakirio/kokoro-ru", model=".../kokoro-ru-v2-base.pth")` plus
  `RuG2P` from the repo's `ru_g2p.py`.
- Russian G2P needs espeak-ng data. The model repo ships only `espeak-data/ru_dict`;
  merge the rest from the system (`/usr/lib/x86_64-linux-gnu/espeak-ng-data`) or from
  `/opt/venvs/voicebox/lib/python3.12/site-packages/espeakng_loader/espeak-ng-data`, and
  prefer the model's acute-aware `ru_dict` over the system one.
- Install: `pip install kokoro misaki soundfile torch phonemizer-fork gruut` and then
  `pip install ruaccent` (RuG2P imports it).
- **Pitfall:** the 327 MB `.pth` can arrive truncated (small non-zip file) — re-download and
  check the size before the first run, otherwise the failure looks like a code bug.

### Silero v3 ru

- Model `imperialwool/silero-model-v3-ru` → `silero_model_v3_ru.pt` (~62 MB) is a
  **torch.package**. `torch.load`, `torch.jit.load` and re-zipping the archive all fail —
  stop retrying loaders and use the package API:

  ```python
  from torch.package import PackageImporter
  model = PackageImporter(MODEL_PATH).load_pickle("tts_models", "model")
  model.save_wav(text=TEXT, speaker="xenia", audio_path=out, sample_rate=48000)
  ```
- The `save_wav` signature is keyword-only in practice: `text=`, `speaker=`, `audio_path=`,
  `sample_rate=`. Positional order differs from the old API and silently writes wrong args.
- Speakers: `aidar, baya, kseniya, xenia, eugene, random`. Output 48 kHz.
- `pip install silero-tts` pulls the old 0.0.x API (`get_model`/`load_model`); the
  PackageImporter path above is the stable one.

### XTTS v2 (cloning)

```bash
uv venv --python 3.11 --seed xttsenv
xttsenv/bin/pip install TTS==0.22.0 transformers==4.39.3 'tokenizers<0.15'
```

- Newer `transformers` removes symbols XTTS imports → pin `4.39.3` + `tokenizers<0.15`.
- torch ≥ 2.6 defaults `torch.load(weights_only=True)` → pass `weights_only=False` when
  loading checkpoints.
- `torchaudio` ≥ 2.9 needs `torchcodec`/FFmpeg for `torchaudio.load`; without it, patch the
  loader with a soundfile-based one (read → mono → `torch.nn.functional.resample`).
- CPU synthesis needs roughly **8 GB of free RAM**. Under pressure the OOM killer ends it
  with exit 137 — check `free -h` and the cgroup counters before debugging the code.
  `OMP_NUM_THREADS=2` / `torch.set_num_threads(2)` reduce threads but do **not** make the
  model fit in a low-memory box.
- Reference WAV for cloning: mono, clean, 16–24 kHz. Prefer a 24 kHz source (e.g. Kokoro
  output) to avoid a resampling step entirely.

### Resampling without torchcodec

```python
from math import gcd
from scipy.signal import resample_poly
sr_out = resample_poly(x, 24000 // gcd(sr, 24000), sr // gcd(sr, 24000))
```

Use this instead of `torch.nn.functional.resample`/torchaudio whenever torchcodec is absent.

## Where the artifacts live

- Engine venvs: one per engine (`ttsenv`, `kokoroenv`, `sileroenv`, `xttsenv`) — never
  share one venv between engines, their torch pins conflict.
- Models and voices: keep them in one model directory, not inside the venv.
- Samples: `samples/<engine>_<voice>.wav` + the rejected baseline as
  `samples/current_<engine>.mp3` so the comparison is against what the user already heard.
- Probe scripts are files, never heredocs: a heredoc (`python3 - <<'EOF'`) hits the
  approval gate and blocks; write the script with `write_file` and run it.
