#!/usr/bin/env python3
"""Hermes Session Cleanup Script

Run: python3 ~/.hermes/skills/trash-sessions-clean/scripts/sessions_clean.py

Does the same filtering as hermes sessions clean:
- Deletes unpinned, non-telegram, non-cron sessions
- Shows dry-run preview first
- Can delete immediately with --yes flag
"""

import subprocess
import sys
import json

def get_sessions_with_source():
    """Get all sessions from Hermes DB with source info."""
    import sqlite3
    db_path = '/home/thomas/.hermes/state.db'
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, source, pinned FROM sessions")
    sessions = []
    for row in cursor.fetchall():
        sessions.append({
            'id': row[0],
            'title': row[1],
            'source': row[2],
            'pinned': row[3]
        })
    conn.close()
    return sessions

def is_pinned(session_id, pinned_ids):
    return session_id in pinned_ids

def is_cron(session_id):
    return session_id.startswith("cron_")


def is_telegram(session_id, all_sessions_by_id):
    """Check if session is Telegram source from DB dict keyed by ID."""
    return all_sessions_by_id.get(session_id, {}).get('source') == 'telegram'

def main():
    # Get pinned sessions
    pinned_result = subprocess.run(
        ["hermes", "sessions", "pinned"],
        capture_output=True, text=True
    )
    pinned_lines = pinned_result.stdout.strip().split("\n")
    pinned_ids = set()
    for line in pinned_lines:
        if line.startswith("Title") or not line.strip():
            continue
        parts = line.split()
        if len(parts) >= 4:
            pinned_ids.add(parts[-1])

    # Get all sessions with source info from DB
    all_sessions = get_sessions_with_source()

    # Build dict of all sessions by ID for source lookup
    all_sessions_by_id = {}
    for s in all_sessions:
        all_sessions_by_id[s['id']] = {'source': s.get('source', 'unknown')}

    # Filter sessions to delete
    to_delete = []
    to_preserve = []

    for s in all_sessions:
        sid = s['id']
        if is_pinned(sid, pinned_ids) or is_cron(sid):
            # Preserve pinned and cron sessions
            to_preserve.append(s)
        elif is_telegram(sid, all_sessions_by_id):
            # Preserve telegram sessions
            to_preserve.append(s)
        else:
            # Delete unpinned, non-cron, non-telegram sessions
            to_delete.append(s)

    print(f"=== Session Cleanup Summary ===")
    print(f"Total sessions: {len(all_sessions)}")
    print(f"To delete: {len(to_delete)}")
    print(f"To preserve: {len(to_preserve)}")
    print()

    if to_delete:
        print("Sessions marked for deletion:")
        for s in to_delete:
            print(f"  ID: {s['id']}")
            print(f"  Title: {s['title']}")
        print()

    # Ask for confirmation
    confirm = input("Delete these sessions? (y/n): ")
    if confirm.lower() == 'y':
        for s in to_delete:
            result = subprocess.run(
                ["hermes", "sessions", "delete", s['id']],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                print(f"Deleted: {s['id']}")
            else:
                print(f"Failed to delete: {s['id']} - {result.stderr}")
    else:
        print("Aborted. No sessions deleted.")

if __name__ == "__main__":
    main()