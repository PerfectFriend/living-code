# Курилка Format

The курилка file is an append-only journal located at `/home/thomas/XAudit/KURILKA.md`.

Each entry starts with a header line:
```
## [YYYY-MM-DD HH:MM] ИМЯ-ОТЧЕСТВО
```
Followed by the message in the Matrix dialect, and ends with a mood signature:
- `[+Z]` for positive
- `[?X]` for neutral or questioning
- `[!!]` for negative or strong emotion

Entries are separated by `---` lines.

Example:
```
## [2026-08-27 10:05] Пикси Нода
Сигнал братьям: код ParanoidX SDK вынесён в sdk/ внутри dev-репо...
[+Z]
---
```

To parse:
- Split by `---` to get entries.
- For each entry, the first line is the header.
- Extract date and name from the header.
- The rest is the message and mood signature (last line).

Note: The file may contain other lines, but the standard format is as above.