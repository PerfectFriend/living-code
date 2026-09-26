---
name: trash-sessions-clean
description: Clean unpinned sessions excluding telegram and cron.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [sessions, cleanup, maintenance]
requires: [hermes-cli]
---

# Trash Sessions Clean

Removes all sessions that meet ALL three conditions:

1. **Not pinned** — session has no `pinned=1` flag in the DB
2. **Not Telegram** — `source` field in DB ≠ `"telegram"` (protects ALL telegram sessions, not just by ID pattern)
3. **Not cron** — `source` field in DB = `"cron"` (protects ALL cron sessions, not just IDs starting with `cron_`)

## Sessions Preserved

- **Pinned sessions** — durable keep flag, exempt from auto-archive
- **Telegram sessions** — chat history, user-important threads (2 sessions: Cathedral Code Machine + Marketing GlobVis)
  - Protected by `source='telegram'` in DB, NOT just by ID pattern
- **Cron sessions** — scheduled jobs (201 sessions in DB, all key rotation monitors, living code projects, etc.)
  - Protected by `source='cron'` in DB, NOT just IDs starting with `cron_`

## What Gets Deleted

Only sessions that are unpinned, non-telegram, and non-cron. In the current environment: **2 sessions** (1 desktop source + 1 cli source) marked for deletion after confirming with `y`. Previously the script only protected by ID pattern (`cron_`), missing telegram sessions with non-cron IDs and failing to detect telegram source from DB.

### DB Source Distribution (Current Environment)

- `cli`: 1 session
- `cron`: 201 sessions
- `desktop`: 7 sessions (some may be pinned)
- `telegram`: 2 sessions (Cathedral Code Machine + Marketing GlobVis)
- `unknown`: 1 session (Marketing GlobVis)

Result: 2 sessions marked for deletion out of 212 total (1.0% deletion rate).

## Usage

- `hermes sessions clean --dry-run` — show what would be deleted
- `hermes sessions clean --yes` — delete immediately (skips pinned/telegram/cron)

## Cron Schedule (paused by default)

```bash
hermes cron create "unpinned-sessions-cleanup" \
  --schedule "0 3 * * *" \
  --script "hermes sessions clean --dry-run" \
  --name "Clean unpinned sessions at 3AM" \
  --paused true
```

To enable later: `hermes cron enable unpinned-sessions-cleanup`

## Important

- Filtering is done by querying the SQLite DB (`state.db`) for the `source` field
- All telegram sessions are protected regardless of their ID pattern
- All cron sessions are protected regardless of their ID pattern
- Only truly orphaned sessions (source='unknown', source='desktop', source='cli') are candidates for deletion
- Default safe behavior: script aborts when user types 'n' (no deletion)