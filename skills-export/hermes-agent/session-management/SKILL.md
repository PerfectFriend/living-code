---
name: session-management
description: Manage Hermes sessions (list, delete, pin)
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
hermes pin add <session_id>
```
To unpin:
```bash
hermes pin remove <session_id>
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
pinned_sessions=$(hermes pin list 2>/dev/null | awk 'NR>2 {print $NF}' || echo "")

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
- `hermes pin list` shows pinned sessions; if the command fails (no pins), it returns an empty list.
- Always verify before deleting; you can omit `--yes` to confirm interactively.
- Deleting a session removes it permanently; you cannot recover it unless you have a backup.

### References
- `references/session-commands.md` – quick reference table.
- `scripts/delete-non-pinned-sessions.sh` – ready-to-run script.

### Related Skills
- `llamacpp-provider-setup` – for configuring local LLM provider.
- `xtts-voice-cloning` – for voice output (uses Piper TTS).