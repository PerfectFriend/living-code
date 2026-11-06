---
name: session-management
description: Manage Hermes sessions (list, delete, pin, recover lost)
tags: [session, management, cli]
---
## Manage Hermes Sessions

**Trigger:** User wants to list, delete, or pin Hermes sessions (e.g., to clean up old sessions, pin important ones).

### When to Use
- You have accumulated many sessions and want to remove old or unused ones.
- You want to pin a session to keep it from being auto-deleted by cleanup routines.
- You need to list sessions to see their IDs, titles, and last activity.

### Commands

#### List Sessions
```bash
hermes sessions list
```
Shows a table of all sessions with ID, title, workspace, last active time.

#### Delete a Session
```bash
hermes sessions delete --yes <session_id>
```
Deletes the session and all its messages. Use `--yes` to skip confirmation.

#### Delete All Non-Pinned Sessions
To delete every session that is **not** pinned:
1. List sessions:
   ```bash
   hermes sessions list
   ```
2. Identify unpinned sessions (those without a pin icon or not listed in `hermes pin list`).
3. Delete each with the delete command above, or use a script (see below).

#### Pin a Session
```bash
hermes sessions pin <session_id>
```
To unpin:
```bash
hermes sessions unpin <session_id>
```
To list pinned sessions:
```bash
hermes sessions pinned [--json]
```

### Example: Delete All Non-Pinned Sessions (Script)
Save the following as `delete-non-pinned-sessions.sh` and run it:
```bash
#!/bin/bash
# Delete all non-pinned sessions
# Requires: hermes CLI

# Get list of all session IDs
all_sessions=$(hermes sessions list | awk 'NR>2 {print $NF}')
# Get list of pinned session IDs
pinned_sessions=$(hermes sessions pinned 2>/dev/null | awk 'NR>2 {print $NF}' || echo "")

# Delete each session that is not pinned
for sid in $all_sessions; do
    if [[ ! " $pinned_sessions " =~ " $sid " ]]; then
        echo "Deleting session $sid"
        hermes sessions delete --yes "$sid"
    fi
done
```
Make it executable: `chmod +x delete-non-pinned-sessions.sh`

### Notes
- The `hermes sessions list` output includes a header and a separator line; the session ID is the last column.
- `hermes sessions pinned` shows pinned sessions; if there are none, it returns an empty list.
- Always verify before deleting; you can omit `--yes` to confirm interactively.
- Deleting a session removes it permanently; you cannot recover it unless you have a backup.

### Recover a "Vanished" Session
A session missing from the Desktop sidebar is almost never deleted. Diagnose first, then restore:
1. Find it: `session_search` tool with `query=<keywords>`, or `hermes sessions browse --limit 500 | grep -i <title>`.
2. Check why it vanished (read-only, no writes while Hermes runs):
   ```bash
   sqlite3 "file:$HOME/.hermes/state.db?mode=ro" \
     "SELECT archived, pinned, hidden, end_reason, compression_failure_error FROM sessions WHERE id='<id>'"
   ```
   - `end_reason='session_reset'` → the window was reset (/new or auto): the conversation is intact but no longer listed; the successor session carries `parent_session_id = <id>`.
   - `archived=1` or `hidden=1` → soft-hidden; run `hermes sessions repair --check-only` and read `hermes sessions recover --help` before touching anything.
   - `compression_failure_error` set (e.g. `backoff:ceiling_exhausted`) → the session hit the compression ceiling: do NOT continue it; restore into a fresh session instead.
3. Restore the information:
   - Full transcript: `hermes sessions export --format md --session-id <id>` (writes `<hermes home>/session-exports/<id>-session.md`).
   - Read pieces in-chat: `session_search` tool with `session_id` + `around_message_id`, or the link `@session:default/<id>`.
4. Nothing in the DB? Fall back to the flash-drive backup (`/run/media/thomas/F2DB-14E5`, `backups/home_thomas/`) for an older state.db.

### References
- `references/session-commands.md` – quick reference table.
- `references/state-db-maintenance.md` – компакция/чистка state.db (VACUUM, state_meta, массовый delete старых сессий, окно остановленного gateway).
- `references/self-health-cron.md` – рецепт recurring self-health крона: пауза всех джобов на время обслуживания, затем resume.
- `scripts/delete-non-pinned-sessions.sh` – ready-to-run script.
- `scripts/self_health.sh` – готовый скрипт самопроверки/обслуживания для cron (после `cron create` подставить свой job id в SELF_ID).

### Related Skills

- `xtts-voice-cloning` – for voice output (uses Piper TTS).