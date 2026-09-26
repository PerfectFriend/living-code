# Session 2026-08-17: Critical Fixes Applied

## Summary
Fixed multiple critical issues in the Living Code Pipeline that were preventing cron jobs from running correctly overnight.

## Issues Fixed

### 1. Windows Paths in Linux Scripts (Critical)
**Files affected:**
- `/home/thomas/LivingCode/scripts/extinction.py` - lines 18-19: `C:/Users/tomas/the-grimoire/ru` → `/home/thomas/the-grimoire/ru`, `C:/Vault` → `/home/thomas/Documents/ObsidianVault`
- `/home/thomas/LivingCode/scripts/model_registry.py` - line 144: `C:/LivingCode` → `/home/thomas/LivingCode`
- `/home/thomas/LivingCode/scripts/cycle_start.py` - line 19: `Path("/home/thomas/the-grimoire/ru")` correct, but `encrypted_comm.py` and `model_registry.py` paths fixed
- `/home/thomas/.hermes/scripts/cycle_start_cron.py` - line 25: cwd `/home/thomas/GodModeCoder/scripts` → `/home/thomas/LivingCode/scripts`
- `/home/thomas/.hermes/scripts/wrappers/living-code-extinction-check.sh` - line 3: `~/GodModeCoder/scripts` → `/home/thomas/LivingCode/scripts`

### 2. GitHub Remote Repositories Missing
**Problem:** `git push` failing with "Repository not found" - remotes pointed to non-existent repos
**Fixed:** Updated remotes to actual existing cycle-repos:
- `LivingCode/Projects/cybertarot` → `LivingCode-cybertarot-cycle-12318`
- `LivingCode/Projects/elemental-life` → `LivingCode-elemental-life-cycle-12317`
- `LivingCode/Projects/elemental-life-2` → `LivingCode-elemental-life-2-cycle-12317`
- `LivingCode/Projects/LivingCode-main_menu_ui-001` → `LivingCode-main_menu_ui-001` (already correct)
- `GodModeCoder/Projects/superguard` → `LivingCode-superguard-cycle-12320`
- Switched to HTTPS remotes (GitHub PAT via `gh auth`) since SSH keys not working

### 3. Promote Check Exit Code Logic
**Problem:** `promote_check.py` exited with code 1 when "no projects ready for promotion" - treated as error by cron
**Fixed:** Changed exit code to 0 for normal "no promotions" case (exit 1 only on actual error)

### 4. API Key Duplication in Hermes Auth (Critical)
**Problem:** `monitor_llm_keys.sh` (runs every 30 min) added duplicate keys because `hermes auth add` is not idempotent
- NVIDIA: 55 credentials → 10 (1 env + 9 manual)
- OPENCODE-ZEN: 24 credentials → 12 (1 env + 11 manual)
- Duplicate labels: `llm-key-1786797979` ×2, `llm-key-1786797980` ×3, `llm-key-1786797981` ×2, `llm-key-218290-3` ×2

**Fixes applied to `/home/thomas/.hermes/scripts/monitor_llm_keys.sh`:**
1. **Explicit labels** -- `--label "nvapi-XXXX"` / `"sk-XXXX"` based on key prefix
2. **Registry tracks full key** -- `provider:full_key` in `added_keys_registry.txt`
3. **Sanity check** at end of run -- if credential count > keys in LLM-API-KEYS.md, removes excess from end
4. **Manual cleanup** -- removed all duplicates via `hermes auth remove` by index

### 5. Tailscale Mesh
**Status:** Only `totomoto` online (Windows), 4 nodes offline: `lenovo` (torquemada), `dell`, `unsloth-studio`, `ubuntu-server`
**Action needed:** Run `tailscale up` on offline nodes

## Current Cron Job Status (Post-Fixes)

| Job | Schedule | Status |
|-----|----------|--------|
| LV-cycle-start | 0 */4 * * * | 🟡 Running (warnings from Tailscale) |
| LV-promote-check | 10 * * * * | ✅ SUCCESS (exit 0) |
| LV-vault-git-sync | 0 4 * * * | 🟢 5/8 repos sync |
| LV-extinction-check | 0 3 * * * | 🟢 Ready |
| key-rotation | */30 * * * * | 🟢 Rotation working |
| LV-journal-comm | */10 * * * * | 🟢 Working |
| LV-vault-sync | */5 * * * * | 🟢 totomoto online |

## Key Files Modified
- `/home/thomas/.hermes/scripts/monitor_llm_keys.sh` - Major rewrite with idempotency fixes
- `/home/thomas/LivingCode/scripts/extinction.py` - Linux paths
- `/home/thomas/LivingCode/scripts/model_registry.py` - Linux paths
- `/home/thomas/LivingCode/scripts/cycle_start.py` - Fixed script paths
- `/home/thomas/.hermes/scripts/cycle_start_cron.py` - Fixed cwd
- `/home/thomas/.hermes/scripts/promote_check.py` - Exit code fix
- `/home/thomas/LivingCode/scripts/promote_check.py` - Exit code fix
- `/home/thomas/.hermes/scripts/vault_git_sync.py` - Updated project list
- `/home/thomas/.hermes/scripts/wrappers/living-code-extinction-check.sh` - Linux path

## Verification Commands
```bash
# Check API key counts
hermes auth list nvidia | grep -c "api_key manual"  # Should be 9
hermes auth list opencode-zen | grep -c "api_key manual"  # Should be 11

# Run monitor to verify no duplicates added
/home/thomas/.hermes/scripts/monitor_llm_keys.sh

# Test promote check
cd /home/thomas/LivingCode/scripts && python3 promote_check.py  # Should exit 0

# Test cycle start
cd /home/thomas/LivingCode/scripts && python3 cycle_start_cron.py
```

## Lessons Learned
1. **Always use path resolver** (`paths.py`) instead of hardcoded paths - Windows→Linux migration left many `C:/` paths
2. **Hermes auth add is NOT idempotent** - must implement deduplication at application level
3. **GitHub remotes need validation** - `gh repo list` before assuming repo exists
4. **Exit codes matter for cron** - "no work to do" should be exit 0, not 1
5. **SSH keys for GitHub** - prefer HTTPS with PAT (`gh auth`) when SSH agent issues