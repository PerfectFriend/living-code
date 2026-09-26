# Session 2026-08-19: Local llama.cpp Migration for Coder Agents

## Summary
Migrated all 7 Living Code coder agents from NVIDIA cloud models to **local llama.cpp (deepseek-coder-v2-16b)**. Achieves 19-25 tok/s, 160k context, $0 API cost on AMD Radeon 780M (Vulkan/RADV).

## Key Changes

### 1. Local Model Infrastructure
- **llama.cpp server**: systemd service `llama-server.service` on port 8081
- **Model**: deepseek-coder-v2-16b Q4_0 (8.9 GB) at `/home/thomas/deepseek-coder-v2-16b-Q4_0.gguf`
- **Context**: 160,000 tokens native
- **GPU**: 16/28 layers offloaded to Radeon 780M via Vulkan/RADV
- **KV Cache**: q8_0 (8-bit, 2x VRAM savings)
- **Health endpoint**: `http://localhost:8081/health` → `{"status":"ok"}`

### 2. Agent Quick Reference Script (`llm_local.py`)
Created `/home/thomas/LivingCode/scripts/llm_local.py` — simple HTTP client for agents:
```bash
# Direct usage
llm-local "Write a Python async HTTP client with retry"
llm-local --system "Output only code, no markdown" "Python fibonacci"
cat prompt.txt | llm-local --json
llm-local --health  # pre-flight check
```

### 3. Smart Wrapper v2 (`living_code_agent_wrapper_v2.py`)
Updated `/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py` with logic:
1. Health check llama.cpp server
2. **Try local first** — direct HTTP POST to `http://localhost:8081/v1/chat/completions`
3. **Fallback chain** if local fails:
   - `nvidia/nemotron-3.5-lightning-30b-a3b` (fast, 128k ctx)
   - `nvidia/nemotron-4-340b` (architecture, 128k ctx)
   - `nvidia/nemotron-3-super-120b-a12b` (deep review, 1M ctx)
4. Trigger next cron job on success

### 4. All 7 Coder Wrappers Updated
| Wrapper | Project | Model | Provider |
|---------|---------|-------|----------|
| `wrapper_superguard.sh` | SuperGuard | deepseek-coder-v2-16b | llamacpp |
| `wrapper_elemental_life.sh` | Elemental Life | deepseek-coder-v2-16b | llamacpp |
| `wrapper_elemental_life_2.sh` | Elemental Life 2 | deepseek-coder-v2-16b | llamacpp |
| `wrapper_cybertarot.sh` | CyberTarot | deepseek-coder-v2-16b | llamacpp |
| `wrapper_producer.sh` | Producer | deepseek-coder-v2-16b | llamacpp |
| `wrapper_auditor.sh` | Auditor | deepseek-coder-v2-16b | llamacpp |
| `wrapper_lord.sh` | Lord of Code | deepseek-coder-v2-16b | llamacpp |

### 5. Actuator Crons (TT- prefix)
Two new crons auto-manage LV pipeline window (00:00-08:00):
- **TT-unpause-actuator** (00:00): `cronjob update --enabled true` for all LV-* jobs
- **TT-pause-actuator** (08:00): `cronjob update --enabled false` for all LV-* jobs
- Both skip themselves (TT-*) and key-rotation

### 6. Daily Health Watchdog (TT-achtung)
Created `tt_achtung.py` — runs daily at **23:45**:
1. Health check (`/health` endpoint)
2. Generation test (simple prompt)
3. **Auto-repair**: restart `llama-server.service` + wait for model load
4. Re-test after repair
5. **Alert to Telegram** if unrecoverable: "ВАСЯ! АРБАЙТЕН, НАХУЙ! ХОРОШ СПАТЬ ТАМ! ТВОЯ БРИГАДА ОСТАЛАСЬ БЕЗ ИНСТРУМЕНТА!"

Cron: `45 23 * * *` as job `5c73cff5b161`

### 7. Hermes Config
```yaml
providers:
  llamacpp:
    name: "llama.cpp (DeepSeek-Coder-V2-Lite 16B)"
    base_url: "http://localhost:8081/v1"
    model: "deepseek-coder-v2-16b"
    discover_models: false
    models:
      deepseek-coder-v2-16b:
        context_length: 160000
        thinking: false
    context_length: 160000
```

## Known Issues
- **Hermes CLI hangs with llamacpp provider**: `hermes chat --provider llamacpp` hangs indefinitely
- **Workaround**: Use `llm_local.py` or direct curl to `localhost:8081/v1/chat/completions`
- Smart wrapper v2 handles this by using direct HTTP API, not Hermes CLI

## Cost Impact
| Component | Before (NVIDIA) | After (Local) |
|-----------|-----------------|---------------|
| Coder agents (4 × ~1h/cycle × 6 cycles/day) | ~$50-200/mo API | $0 |
| Electricity (SER9 24/7) | ~$15/mo | ~$15/mo |
| **Total** | **~$65-215/mo** | **~$15/mo** |

## Verification Checklist
At pipeline start (LV-cycle-start):
- [ ] `llm-local --health` → ✅
- [ ] `curl -s http://localhost:8081/health` → `{"status":"ok"}`
- [ ] Test generation < 5s
- [ ] All 7 wrapper scripts use `MODEL="deepseek-coder-v2-16b" PROVIDER="llamacpp"`
- [ ] TT-actuator crons scheduled (00:00 unpause, 08:00 pause)
- [ ] TT-achtung scheduled (23:45 daily)

## Related Files
- `/home/thomas/LivingCode/scripts/llm_local.py`
- `/home/thomas/.hermes/scripts/living_code_agent_wrapper_v2.py`
- `/home/thomas/.hermes/scripts/tt_achtung.py`
- `/home/thomas/.hermes/scripts/wrappers/*.sh` (7 files)
- `/home/thomas/LivingCode/scripts/AGENT_LLM_QUICKREF.md`