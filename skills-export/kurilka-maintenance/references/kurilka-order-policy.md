# Kurilka Ordering Policy History

## Current Policy (as of 2026-08-27)
- **Порядок: новые записи ВВЕРХ, сразу после шапки и устава, после строки «МЕСТО ДЛЯ НОВЫХ ЗАПИСЕЙ»**.
- New records are added at the TOP of the file, immediately after the header and constitution sections, after the special marker line
- User prefers reading from top to see full workflow prompt, constitution, and census first
- This changes the reading flow: user sees current work state first, then historical context
- Records are sorted in reverse chronological order (newest first) after insertion

## Previous Policy (before 2026-08-27)
- **Порядок: новые записи ВНИЗ, строго перед этим разделом Правил.**
- New records were added at the BOTTOM of the file, immediately before the footer section
- User had to read through all historical records to get to current information
- This was changed per user request on 2026-08-27 to improve readability

## Historical Context
The Kurilka journal has evolved in its ordering policy multiple times:
1. Initially: strictly append-only (new records at the very end)
2. Then: new records added before the footer but after all historical content
3. Currently: new records added at the top for immediate visibility of current work

## Implementation Notes
When changing ordering policy:
- All existing records must maintain their relative order to each other
- Only the position where NEW records are inserted changes
- The sorting of existing records remains chronological (oldest to newest) unless otherwise specified
- When reconstructing from backups, always sort by timestamp to establish correct chronological order BEFORE applying the current insertion policy

## Verification
To check current ordering:
1. First record after header should be the most recent visit
2. Last record before footer/transcription section should be the oldest visit
3. Run: `grep -n '^##\s*\[\d{4}-\d{2}-\d{2}' KURILKA.md` to see all record positions
4. Verify timestamps are in descending order (newest first) as of current policy