# Session 2026-08-18: Cron Fixes for Living Code Pipeline

## Issues Fixed

### 1. LV-node-health Cron (job_id: e6738e2b9396)
**Problem**: Cron failed every minute with "Script not found: /home/thomas/.hermes/scripts/scripts/node_health.py" — wrong path resolution. Also the script crashed on JSON parsing because `nodes/totomoto.json` had a `# HOT` comment line added by Lord Agent.

**Root Cause**: 
- Cron `script` field was set to `scripts/node_health.py` but Hermes expects just the filename relative to `~/.hermes/scripts/`
- The actual working script was at `/home/thomas/LivingCode/scripts/node_health.py`
- Lord Agent was incorrectly adding `# HOT` markers to JSON config files in `/home/thomas/LivingCode/nodes/`

**Fix Applied**:
1. Copied working script to `/home/thomas/.hermes/scripts/node_health.py`
2. Updated cron to use `script: "node_health.py"` with `workdir: "/home/thomas/LivingCode"`
3. Patched `node_health.py` to strip `# HOT` / `# COLD` comment lines before JSON parsing

### 2. Lord Agent (`lord_of_code.py`) - Scope Restriction
**Problem**: Lord Agent was walking the entire `/home/thomas/LivingCode` tree and adding `# HOT`/`# COLD` markers to ALL files including:
- System scripts (`scripts/`, `nodes/`, root `.py`, `.sh`)
- JSON configs (`nodes/totomoto.json`, artifacts/*.json)
- Logs, markdown docs, shell scripts

**Fix Applied** (in `/home/thomas/LivingCode/lord_of_code.py`):
- Restricted `update_hot_cold_markers()` to ONLY process files under `/home/thomas/LivingCode/Projects/*/`
- Added exclusion for non-source extensions: `.json`, `.log`, `.md`, `.txt`, `.sh`, `.bak`, `.backup`, `.pyc`, `.pyo`
- Skip hidden dirs and common build dirs (`__pycache__`, `node_modules`, `venv`, `.git`, `build`, `dist`, `target`)
- If trigger project doesn't exist in Projects/, skip marker updates entirely (no fallback to root)
- Auto-correct bogus `lord-of-code` trigger by reading real project from last `[TRIGGER_AUDITOR]`

### 3. Auditor Wrapper (`wrapper_auditor.sh`) - Trigger Correction
**Problem**: Auditor agent kept writing `[TRIGGER_LORD] lord-of-code` instead of the actual project name from `[TRIGGER_AUDITOR]`.

**Fix Applied**:
- Strengthened prompt with explicit instruction: "используй ТОТ ЖЕ проект, что был в [TRIGGER_AUDITOR]. НЕ пиши 'lord-of-code', пиши название проекта (elemental-life, superguard, cybertarot, elemental-life-2)"
- Updated model to `nvidia/nemotron-3-super-120b-a12b` (was `a3b`)

## Verification

After fixes:
- `LV-node-health` runs successfully every minute, updates `nodes/totomoto.json` without `# HOT` prefix
- `LV-auditor` now writes correct project name in `TRIGGER_LORD` (e.g., `elemental-life`)
- `LV-lord-of-code` processes only actual project code in `Projects/`, leaves system files untouched
- `nodes/totomoto.json` remains valid JSON (no comment lines)

## Commands Used

```bash
# Fix LV-node-health script path
cp /home/thomas/LivingCode/scripts/node_health.py /home/thomas/.hermes/scripts/node_health.py
hermes cronjob update e6738e2b9396 --script node_health.py --workdir /home/thomas/LivingCode

# Patch node_health.py to handle # HOT comments
# (added filter: lines = [line for line in content.split('\n') if not line.strip().startswith('#')])

# Patch lord_of_code.py - restrict to Projects/, auto-correct trigger
# (see full diff in session)

# Patch wrapper_auditor.sh - explicit project instruction
```

## Files Modified

| File | Change |
|------|--------|
| `/home/thomas/.hermes/scripts/node_health.py` | Added comment-line stripping before JSON parse |
| `/home/thomas/LivingCode/lord_of_code.py` | Restricted scope to Projects/, added trigger correction |
| `/home/thomas/.hermes/scripts/wrapper_auditor.sh` | Strengthened prompt for correct TRIGGER_LORD |
| Cron `e6738e2b9396` (LV-node-health) | Updated script path and workdir |