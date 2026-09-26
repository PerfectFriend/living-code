---
name: kurilka_news
description: Read the курилка file and output the latest news.
version: 1
author: Hermes Agent
license: MIT
category: news
metadata.hermes:
  tags: ["news", "kurilka", "reading"]
  related_skills: []
---

Read the курилка file at `/home/thomas/XAudit/KURILKA.md` and output the latest news entries.

## When to Use

Use this skill when you need to read the latest news from the курилка (append-only journal) located at `/home/thomas/XAudit/KURILKA.md`.

## Steps

1. Read the file at `/home/thomas/XAudit/KURILKA.md`.
2. Parse the file to extract entries (each entry starts with `## [date] Name`).
3. Sort the entries by date (newest first).
4. Output the top entries (default 3) in a concise format.

## Pitfalls

- The file might not exist. Check the path.
- The date format must be consistent.
- If the file is empty, output a message.

## References

- See `references/kurilka_format.md` for details on the курилка format.