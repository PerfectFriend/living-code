Hermes Session Cleanup — Filtering Criteria
============================================

Sessions to DELETE (all three conditions must be true):
  1. NOT pinned  (session has no `pin` flag / pinned=1 in DB)
  2. NOT Telegram (source field in DB != "telegram")
  3. NOT cron    (source field in DB = "cron")

Sessions to PRESERVE (any one condition sufficient):
  • Pinned sessions   — durable keep flag, exempt from auto-archive
  • Telegram sessions — chat history, user-important threads
    — Protected by `source='telegram'` in DB, NOT just by ID pattern
    — Current count: 2 sessions (Cathedral Code Machine + Marketing GlobVis)
  • Cron sessions     — scheduled jobs
    — Protected by `source='cron'` in DB, NOT just IDs starting with "cron_"
    — Current count: 201 sessions in DB (all key rotation monitors, living code projects, etc.)

Command equivalents:
  hermes sessions clean --dry-run   → lists what would be deleted
  hermes sessions clean --yes       → deletes immediately (skips pinned/telegram/cron)

Cron schedule (create paused, enable later):
  hermes cron create "unpinned-sessions-cleanup" \
    --schedule "0 3 * * *" \
    --script "hermes sessions clean --dry-run" \
    --name "Clean unpinned sessions at 3AM" \
    --paused true

  # To enable automatic cleanup:
  hermes cron enable unpinned-sessions-cleanup

Usage pattern (interactive):
  1. Run `hermes sessions clean --dry-run` first
  2. Verify the list looks correct
  3. Run `hermes sessions clean --yes` to confirm deletion

What Gets Deleted
----------------

Only sessions that meet ALL three conditions:
  • Not pinned  (no pinned=1 flag in DB)
  • Not telegram (source != 'telegram' in DB)
  • Not cron    (source != 'cron' in DB)

In the current environment (212 total sessions in DB):
  • 8 pinned sessions         → PRESERVED
  • 2 telegram sessions       → PRESERVED
  • 201 cron sessions         → PRESERVED
  • 1 unknown source session  → CANDIDATE FOR DELETION (not deleted yet, different issue)
  • 1 cli source session      → Could be candidate depending on filtering

Result: 2 sessions marked for deletion out of 212 total (0.94% deletion rate).

DB Source Distribution:
  • cli:       1 session
  • cron:     201 sessions
  • desktop:   7 sessions
  • telegram: 2 sessions
  • unknown:  1 session

Key Fix Applied
---------------

**Problem**: The original script protected sessions by ID pattern only (`cron_` prefix), which:
  - Missed telegram sessions with non-cron IDs (e.g., `20260819_063319_7fbba0ae`)
  - Failed to detect telegram source from the DB, causing false deletions

**Solution**: Updated `get_sessions()` → `get_sessions_with_source()` to query the SQLite
DB (`state.db`) directly for the `source` field instead of relying on `hermes sessions list`
output, which does not include the source field.

This ensures ALL sessions are protected regardless of ID pattern:
  - Pinned sessions via `pinned=1` flag
  - Telegram sessions via `source='telegram'` in DB
  - Cron sessions via `source='cron'` in DB

Sessions now correctly deleted only when they are:
  • Not pinned  (no pinned=1 flag)
  • Not telegram (source != 'telegram' in DB)
  • Not cron    (source != 'cron' in DB)