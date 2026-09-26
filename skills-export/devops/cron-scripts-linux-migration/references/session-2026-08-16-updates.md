# Session Updates (2026-08-16)

## KittenTTS Configuration Fix

**Issue:** KittenTTS provider configured but failing in Hermes CLI/gateway.

**Root Cause:** Voice `Jasper` was correct (available in model `KittenML/kitten-tts-nano-0.8-int8`), but Hermes config needed explicit provider + voice selection and the TTS toolset enabled.

**Fix:**
```bash
hermes config set tts.provider kittentts
hermes config set tts.kittentts.voice Jasper
# Ensure tts toolset enabled: hermes tools enable tts
```

**Verification:**
```python
from tools.tts_tool import text_to_speech_tool
result = text_to_speech_tool(text='Тест KittenTTS на русском', provider='kittentts')
# Returns: success=true, file_path=/home/thomas/.hermes/cache/audio/tts_*.mp3
```

**Dependencies confirmed working:**
- `pip install kittentts` (from KittenML GitHub release wheel)
- `pip install soundfile` (for WAV write)
- `ffmpeg` (system) for WAV→MP3 conversion

---

## Textbook Learn Deep Research Rewrite

**File:** `/home/thomas/.hermes/scripts/textbook_learn.py`

**Changes from v1.0 → v2.0:**
- Added `KnowledgeEntry` dataclass for structured knowledge base
- Deep research simulation with category-specific insights (graph, agent, quantization, vllm, rag, lora, mcp, obsidian, hermes, paranoidx, yolo, etc.)
- Auto-generated practical code patterns per category
- Project connection mapping (godmode-coder, superguard, elemental-life, cybertarot, paranoidx, hermes-agent, mlops)
- Related topic linking via semantic similarity
- Tag generation for classification
- Knowledge base persistence to `/home/thomas/Documents/ObsidianVault/KnowledgeBase/`
- Chronicle.md entries with full structured format

**Test results:**
- Loaded 180 topics, 80 🔴, 1 🟡, 99 🟢
- Deep studied: AutoRound (external GitHub), X Algorithm (local), Explee AutoGTM (local)
- Each creates KnowledgeBase JSON + chronicle entry + git commit

---

## TMP Cleanup Pattern

**Accumulated junk in `/tmp`** — 700MB+ of build artifacts, pip caches, hermes snapshots, torchinductor, etc.

**Safe cleanup (preserving system sockets):**
```bash
rm -rf /tmp/hermes-results /tmp/tmpr_* /tmp/tmp* /tmp/pip-* /tmp/Qwen3-TTS /tmp/torchinductor_* /tmp/mc-* /tmp/far2l_* /tmp/jiti /tmp/node-compile-cache /tmp/hermes-snap-*.sh
# Preserve: .ICE-unix, .X11-unix, .XIM-unix, .font-unix, dbus-*, sddm-auth-*, snap-private-tmp, systemd-private-*, hsperfdata_*, plasma-*, playwright-*, rocm.*, uv-*.lock
```