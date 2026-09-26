# Session Management Commands

## List Sessions
```bash
hermes sessions list
```
Shows all sessions with ID, title, workspace, and last active time.

## Delete a Session
```bash
hermes sessions delete --yes <session_id>
```
Deletes the session and all its messages. Use `--yes` to skip confirmation.

## Delete All Non-Pinned Sessions
Use the provided script or manually delete each non-pinned session.

## Pin a Session
```bash
hermes pin add <session_id>
```

## Unpin a Session
```bash
hermes pin remove <session_id>
```

## Example: Delete All Non-Pinned Sessions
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