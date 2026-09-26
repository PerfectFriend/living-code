# Living Code Conveyor/Queue System Reference

## Overview
The conveyor system implements a project queue with automatic promotion from active development to "CompleteProjects" when a project reaches 100% completion (all plan items done, no hot files).

## Key Files

| File | Purpose |
|------|---------|
| `QUEUE.json` | Master queue state: `queue[]`, `active[]`, `completed[]` |
| `STATE.json` (per project) | Machine-readable status: `completion_pct`, `hot_files`, `cold_files`, `plan_total`, `plan_done`, `ready_for_publish` |
| `agents/journal.md` | Structured event log with `[PROMOTION EVENT]` markers |

## QUEUE.json Schema

```json
{
  "queue": [
    {"name": "project-name", "source": "/path/to/source", "priority": 1, "added_at": "ISO8601"}
  ],
  "active": ["project1", "project2", "project3", "project4"],
  "completed": [
    "boss_fight_system",
    {"name": "superguard", "promoted_at": "20260816_232832"}
  ]
}
```

- `queue[]`: Ordered by priority (lower = higher priority). Source can be local path or git repo.
- `active[]`: Currently in `LivingCode/Projects/` - max 4-5 slots
- `completed[]`: String for old entries, object with timestamp for new promotions

## STATE.json Schema (per project)

```json
{
  "project": "superguard",
  "plan_total": 10,
  "plan_done": 10,
  "completion_pct": 100,
  "hot_files": 0,
  "cold_files": 71,
  "last_coder_cycle": "cycle_12315",
  "last_auditor_status": null,
  "ready_for_publish": true,
  "updated_at": "2026-08-16T23:28:32.751693"
}
```

- `plan_total/done`: From PLAN.md checkboxes (`- [x]` / `- [ ]`)
- `hot_files`: Modified in last 24h (Python files)
- `cold_files`: Older than 24h
- `ready_for_publish`: Derived: `completion_pct >= 100 AND hot_files == 0`

## Promotion Flow

```
1. Coder finishes work → calls generate_state.py → STATE.json updated
2. LV-promote-check (cron 10 * * * *) or LV-cycle-start (cron 0 */4 * * *) runs
3. Checks all active projects: if ready_for_publish == true → promote()
4. promote.py:
   a. mv LivingCode/Projects/X → CompleteProjects/X_YYYYMMDD_HHMMSS
   b. Remove X from active[], add to completed[] with timestamp
   c. Pop next from queue[] (highest priority)
   d. Copy from source (Backup/Projects/ or git clone)
   e. Create STATE.json (0% complete) + empty PLAN.md
   f. Add to active[]
   g. Log [PROMOTION EVENT] to journal.md
```

## Cron Jobs

| Job ID | Name | Schedule | Script | Purpose |
|--------|------|----------|--------|---------|
| e14084e3c818 | LV-promote-check | 10 * * * * | promote_check.py | Hourly safety net for promotion |
| e8d24ce90705 | LV-cycle-start | 0 */4 * * * | cycle_start_cron.py | 4-hour cycle start with Phase 0 promotion |

Both deliver to Telegram (`deliver: telegram`) for visibility.

## Scripts in this skill

| Script | Purpose |
|--------|---------|
| `promote.py` | Core promotion logic - can be called manually: `python promote.py project-name` |
| `promote_check.py` | Cron wrapper - exit 0 if promoted, 1 if none, 2 on error |
| `generate_state.py` | Generates STATE.json from PLAN.md + evolution summaries + file mtimes |
| `cycle_start.py` | Full cycle start with Phase 0 promotion check |

## Testing Promotion Manually

```bash
# Set project to 100% complete
cd /home/thomas/LivingCode
python3 -c "
import json
with open('Projects/superguard/STATE.json') as f: s=json.load(f)
s['completion_pct']=100; s['plan_total']=10; s['plan_done']=10; s['ready_for_publish']=True
with open('Projects/superguard/STATE.json','w') as f: json.dump(s,f,indent=2)
"

# Run promotion check
cd /home/thomas/LivingCode/scripts
python3 promote_check.py
```

## Edge Cases

1. **Empty queue**: Promotion succeeds but no new project pulled → active slot count decreases
2. **Multiple ready**: Processes sequentially in active[] order
3. **Missing STATE.json**: Skipped with warning
4. **Source not found**: Creates empty project directory with basic STATE.json + PLAN.md
5. **Already in active**: Skip (idempotent)