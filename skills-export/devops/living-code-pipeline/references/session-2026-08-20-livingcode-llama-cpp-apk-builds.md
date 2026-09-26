# Session 2026-08-20: Living Code Protocol — llama.cpp Integration, Agent Wrappers, APK Builds

## Context
User requested: test local deepseek-coder-v2-16b on llama.cpp, apply model manifest to Living Code Protocol, update all cron agents to use local model, audit 3 projects, build all APKs for device testing.

## Key Outcomes

### 1. Local LLM (llama.cpp) Setup
- **Server**: `http://localhost:8081/v1` (systemd service `llama-server.service`)
- **Model**: `deepseek-coder-v2-16b` (Q4_0, 160k context, 19-25 tok/s on AMD 780M via Vulkan/RADV)
- **Health**: `GET /health` → `{"status":"ok"}`
- **Direct API works perfectly**; Hermes CLI `--provider llamacpp` times out (known bug)

### 2. Agent Wrapper Updates
Created/updated:
- **`/home/thomas/LivingCode/scripts/llm_local.py`** — Simple HTTP client for agents (bypasses Hermes CLI)
- **`/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py`** — Smart wrapper: tries local llama.cpp first, falls back to Hermes CLI (NVIDIA)
- **All cron wrappers updated** (`wrapper_*.sh` in `.hermes/scripts/` and `.hermes/scripts/wrappers/`) to use `deepseek-coder-v2-16b` + `llamacpp` provider
- **TT-achtung cron** (`/home/thomas/.hermes/scripts/tt_achtung.py`) — Daily 23:45 health check + auto-repair + Telegram alert

### 3. Project Audit Results
| Project | Readiness | Key Issues |
|---------|-----------|------------|
| **elemental-life** (React+Capacitor) | 75% | Core ready, needs JDK for Android build (fixed), puzzle levels untested on device |
| **cybertarot** (React+Vite) | 45% | Core logic broken (78-card deck, rarity, ManaWell, mint) — TDD repair needed |
| **elemental-life-2** (Flutter) | 60% | **Duplicate** of elemental-life; Flutter UI better, Python engine evolved; **no wallet/crypto/GodModeCoder** |

### 4. APK Builds — All in `~/ApkExport/`
| APK | Size | Type | Build Notes |
|-----|------|------|-------------|
| `elemental-life.apk` | 8.2 MB | Debug (Capacitor) | Required fixing `# HOT` comments in all Gradle/XML/Java files |
| `cybertarot.apk` | 4.2 MB | Debug (Capacitor) | Added Capacitor, `local.properties` with `sdk.dir=/home/thomas/Android/Sdk` |
| `elemental-life-2.apk` | 16.5 MB | **Release** (Flutter, arm64) | `flutter build apk --release --split-per-abi` (150MB debug → 16MB release) |

### 5. Capacitor Android Build Pitfalls
- **ANDROID_HOME** must be in `android/local.properties`: `sdk.dir=/home/thomas/Android/Sdk`
- **`# HOT` comments** in generated Gradle/XML/Java break compilation — strip line 1 from all source files
- **README.md** in `res/` directories breaks resource merger — delete all `README.md` under `app/src/main/res/`
- **Assets** `README.md` in `app/src/main/assets/` breaks packaging — delete
- **JDK**: OpenJDK 21 Temurin via SDKMAN at `/home/thomas/.sdkman/candidates/java/current`

### 6. Flutter Release Build Optimization
```bash
# Debug: ~150 MB
flutter build apk --debug

# Release + split-per-abi: ~16 MB per arch
flutter build apk --release --split-per-abi
# Outputs: app-armeabi-v7a-release.apk, app-arm64-v8a-release.apk, app-x86_64-release.apk
```

### 7. Living Code Agent Usage (for agents)
```bash
# Direct llama.cpp (fast, no Hermes CLI)
llm-local "Write Python async HTTP client with retry"
llm-local --system "Output only code" "Python fibonacci"
cat prompt.txt | llm-local --json

# Wrapper with fallback + cron trigger
python3 /home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py \
  "PROMPT" "NEXT_JOB_ID" "deepseek-coder-v2-16b" "llamacpp"
```

## Files Created/Modified
- `/home/thomas/LivingCode/scripts/llm_local.py` — Agent HTTP client
- `/home/thomas/LivingCode/scripts/AGENT_LLM_QUICKREF.md` — Quick reference
- `/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py` — Smart wrapper
- `/home/thomas/.hermes/scripts/tt_achtung.py` — Daily health check cron
- `/home/thomas/.hermes/scripts/wrapper_*.sh` — All 7 cron wrappers updated
- `/home/thomas/LivingCode/reports/projects_readiness_20260820.md` — Full audit
- `/home/thomas/LivingCode/reports/boss_fight_review_20260819.md` — Deleted project review
- `~/ApkExport/` — All 3 APKs for device testing

## Next Steps (User Priority)
1. Device test all 3 APKs on smartphone
2. Fix cybertarot core logic (TDD: 10 items in PLAN.md)
3. elemental-life: test TON wallet flow, complete puzzle levels
4. elemental-life-2: decide merge vs delete (duplicate of elemental-life)
5. Add Capacitor to cybertarot for proper APK (done), test Ollama integration
6. Privacy Policies, PWA manifests, store listings for all 3