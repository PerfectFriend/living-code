# Session 2026-08-19: TT-Actuator Cron Jobs for Living Code Protocol

## Problem
User wanted automatic on/off switching of the entire Living Code Protocol by schedule to avoid conflicts with manual work sessions (which run during day hours).

**User's requirement**: "сделай один крон - актуатор. который снимает с паузы все другие LV- кроны в указаное время и потом обратно ставит их на паузу в другое указаное время... чтобы он работал с 00 00 до 08 00 когда гарантировано все другие сессии остановлены и все модели свободны и готовы к использованию, чтобы не было конфликтов с моей ручной работой"

## Solution Implemented

### Two Actuator Cron Jobs (prefix `TT-` to avoid self-matching)

| Job ID | Name | Schedule | Script | Purpose |
|--------|------|----------|--------|---------|
| 322b7cb305d8 | TT-unpause-actuator | `0 0 * * *` (midnight) | `lv_unpause_actuator.sh` | Unpause all LV-* crons |
| 6ef8b8ff0beb | TT-pause-actuator | `0 8 * * *` (8 AM) | `lv_pause_actuator.sh` | Pause all LV-* crons |

### Scripts Created

**`/home/thomas/.hermes/scripts/lv_unpause_actuator.sh`**:
```bash
#!/bin/bash
# Unpauses all LV-* cron jobs except actuators themselves
JOB_IDS=$(cronjob list | grep -o '"job_id": "[^"]*"' | grep 'LV-' | sed 's/"job_id": "\([^"]*\)"/\1/')
for JOB_ID in $JOB_IDS; do
    if [[ "$JOB_ID" == *"actuator"* ]] || [[ "$JOB_ID" == *"LV-pause"* ]] || [[ "$JOB_ID" == *"LV-unpause"* ]]; then
        continue
    fi
    cronjob update --job_id "$JOB_ID" --enabled true
done
```

**`/home/thomas/.hermes/scripts/lv_pause_actuator.sh`**:
```bash
#!/bin/bash
# Pauses all LV-* cron jobs except actuators themselves
JOB_IDS=$(cronjob list | grep -o '"job_id": "[^"]*"' | grep 'LV-' | sed 's/"job_id": "\([^"]*\)"/\1/')
for JOB_ID in $JOB_IDS; do
    if [[ "$JOB_ID" == *"actuator"* ]] || [[ "$JOB_ID" == *"LV-pause"* ]] || [[ "$JOB_ID" == *"LV-unpause"* ]]; then
        continue
    fi
    cronjob update --job_id "$JOB_ID" --enabled false
done
```

### Key Design Decisions

1. **Prefix `TT-` instead of `LV-`** — actuators don't match their own `LV-*` filter, avoiding self-pause/unpause (user's clever insight: "они и себя нашли бы тоже с таким префиксом")

2. **Both scripts use `no_agent: true`** — no LLM session spawns, zero session overhead

3. **Protection of non-LV jobs** — `key-rotation` (8193679a7473) and `Clean unpinned sessions` (dd87f895987c) are not touched because they don't start with `LV-`

4. **Schedule**: Protocol runs **00:00–08:00** daily when user's manual sessions are stopped, models are free, no conflicts

### Operation Flow

```
00:00  → TT-unpause-actuator fires → all 24 LV-* jobs enabled → pipeline runs 8 hours
08:00  → TT-pause-actuator fires   → all 24 LV-* jobs paused  → silent until next midnight
```

### Verification Commands

```bash
# Check actuator status
hermes cronjob list | grep -E "TT-(unpause|pause)"

# Manual trigger for testing
hermes cronjob run 322b7cb305d8  # unpause
hermes cronjob run 6ef8b8ff0beb  # pause

# Verify LV jobs state
hermes cronjob list | grep "LV-" | grep -E "enabled|paused"
```

### Integration with Pipeline

The actuators wrap the existing Living Code 4-hour pipeline:
- Pipeline naturally runs at 00:00, 04:00, 08:00 (every 4h)
- With actuators: only the 00:00 and 04:00 cycles run; 08:00 cycle is paused before it starts
- Next day 00:00 → unpause → pipeline resumes

### Files Added
- `/home/thomas/.hermes/scripts/lv_unpause_actuator.sh`
- `/home/thomas/.hermes/scripts/lv_pause_actuator.sh`
- Cron jobs: `TT-unpause-actuator` (322b7cb305d8), `TT-pause-actuator` (6ef8b8ff0beb)