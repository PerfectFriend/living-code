# Session 2026-08-18: Session Spam Fix - Pausing All LV Crons

## Problem
User reported constant creation of new agent sessions causing spam/flood. Every `delegate_task` call or `cronjob action='run'` creates a new isolated session. Over time this creates hundreds of abandoned sessions cluttering the system.

**User's exact words**: "я вижу что постоянно создаются какие-то рабочие сессии... этот весь спам надо прекратить... либо ты используешь одну и ту же сессию в дальнейшем... либо ты после завершения работы агента удаляешь ненужную тебе сессию"

## Root Cause
- `delegate_task` spawns a new subagent with isolated context → new session created each call
- `cronjob action='run'` fires job immediately in background → new session created each fire
- No cleanup of completed/failed sessions → accumulation over time
- LV pipeline has 24 cron jobs, many running every 15-60 minutes → massive session creation

## Immediate Fix Applied
**Paused ALL 24 LV cron jobs** to stop the flood while designing proper solution:

```bash
# All 24 jobs paused via cronjob action='pause'
# Verified: all 24 now show "state": "paused", "enabled": false
```

| Job ID | Name | Schedule | Status |
|--------|------|----------|--------|
| 9a0002295b51 | LV-extinction-check | 0 3 * * * | paused |
| d63b06c71b4b | LV-graph-pulse-export | 0 */4 * * * | paused |
| 1d5f814c6b5a | LV-backup-skills-to-flash | 0 3 * * * | paused |
| 8193679a7473 | key-rotation | */30 * * * * | paused |
| 9773866ed22c | LV-coder-superguard | 0 0,4,8,12,16,20 * * * | paused |
| f9365e6513e5 | LV-coder-elemental-life | 0 1,5,9,13,17,21 * * * | paused |
| ecc3105fe44d | LV-coder-cybertarot | 0 2,6,10,14,18,22 * * * | paused |
| 2e4da3acd07b | LV-coder-elemental-life-2 | 0 3,7,11,15,19,23 * * * | paused |
| bf9ae9bb523d | LV-auditor | 15 * * * * | paused |
| 12aa48017088 | LV-lord-of-code | 20 * * * * | paused |
| 3afe931bdf6c | LV-producer | 25 * * * * | paused |
| 004fdb156a82 | LV-artist | 30 0,2,4,6,8,10,12,14,16,18,20,22 * * * | paused |
| a1efc19ab826 | LV-dj-musician | 40 1,3,5,7,9,11,13,15,17,19,21,23 * * * | paused |
| da6991877b14 | LV-searcher | 50 * * * * | paused |
| 3e18b5951ee5 | LV-professor | */30 * * * * | paused |
| c5d9ce6a37b3 | LV-journal-comm | */10 * * * * | paused |
| e9cecea7874b | LV-inquisitor | 35 * * * * | paused |
| e169a2b3db99 | LV-supervisor | 45 * * * * | paused |
| e8d24ce90705 | LV-cycle-start | 0 */4 * * * | paused |
| ad747df8b74b | LV-vault-sync | */30 * * * * | paused |
| 9b02899a0169 | LV-model-sync | 0 2 * * 0 | paused |
| e6738e2b9396 | LV-node-health | */1 * * * * | paused |
| e70975dcbd0b | LV-night-artist | */30 2-5 * * * | paused |
| 4625865cc4dc | LV-night-musician | */30 2-5 * * * | paused |

## Long-Term Solution Design Needed

### Option 1: Reuse Single Session for Delegate Tasks
- Create one persistent `orchestrator` session at startup
- All `delegate_task` calls route to this session via `steer`/`list` actions
- Requires Hermes config: `delegation.max_spawn_depth > 1` for orchestrator role

### Option 2: Cron Job Session Cleanup
- Add `no_agent: true` to all cron jobs that don't need LLM reasoning (script-only)
- For LLM jobs: implement `continuity: true` so job carries context across runs
- Add periodic cleanup cron: `hermes session delete --older-than 7d` (if API exists)

### Option 3: Native Hermes Session Management
- Check if Hermes has built-in session TTL/cleanup config
- Configure `session.max_age` or `session.cleanup_interval` in config.yaml
- Use `session-management` skill to periodically clean abandoned sessions

### Option 4: Consolidate Cron Jobs
- Merge frequent lightweight jobs (node-health, journal-comm, vault-sync) into single supervisor script
- Reduce 24 jobs → ~8 core jobs with internal scheduling
- Fewer cron entries = fewer session spawns

## Recommended Approach (Hybrid)
1. **Immediate**: Keep all paused until fix designed
2. **Short-term**: Convert script-only jobs to `no_agent: true` (no LLM session)
3. **Medium-term**: Add continuity to LLM jobs + consolidate frequent jobs
4. **Long-term**: Request Hermes core session TTL feature or implement cleanup cron

## Next Steps
1. Analyze which jobs truly need LLM vs script-only
2. Convert `LV-node-health`, `LV-journal-comm`, `LV-vault-sync`, `LV-cycle-start`, `LV-model-sync`, `key-rotation`, `LV-backup-skills-to-flash`, `LV-extinction-check`, `LV-graph-pulse-export` → `no_agent: true`
3. For remaining LLM jobs: enable `continuity: true` to reuse session context
4. Create single `LV-master-cron` that runs every 5 min and internally dispatches to sub-tasks
5. Resume jobs one by one after verification

## Commands to Resume (when ready)
```bash
# Resume individual jobs after fix
hermes cronjob resume <job_id>
# Or batch resume
for id in <list>; do hermes cronjob resume $id; done
```