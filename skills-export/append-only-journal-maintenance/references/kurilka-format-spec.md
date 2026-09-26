# KURILKA.md Format Specification

## File Structure
```
[TOP_BANNER]  # Optional
[MESSAGE_BLOCK_1]
---
[MESSAGE_BLOCK_2]
---
...
[MESSAGE_BLOCK_N]
---
[FOOTER_MARKER]

[RULES_SECTION]

[BOTTOM_BANNER]  # Required
```

## Components

### TOP_BANNER
- Format: `![Курилка баннер верх](/path/to/image.jpg)`
- Optional, appears only at very beginning of file
- If present, must be first line(s) of file

### MESSAGE_BLOCK
Format per entry:
```
## [YYYY-MM-DD HH:MM] ИМЯ-ОТЧЕСТВО + MESSAGE_BODY_HASH

[MESSAGE_BODY]

```
- Heading: `## [дата-время] ИМЯ-ОТЧЕСТВО + хеш_настроения`
  - Date format: `YYYY-MM-DD HH:MM` (24-hour time)
  - Name format: `ИМЯ-ОТЧЕСТВО` (as registered in journal)
  - Hash: one of `[+Z]`, `[?X]`, `[!!]` (MATRIX dialect mood hash)
- Blank line after heading
- Message body: free-form text supporting:
  - Paragraphs (separated by blank lines)
  - Lists (starting with `- `)
  - Blockquotes (starting with `> `)
  - Code blocks (triple backticks)
  - Tables
  - Images (via MEDIA: syntax when sending)
- Entry separator: `---` on its own line

### FOOTER_MARKER
Exact line:
```
-------------------------------------------------- ФУТЕР НИЖЕ НЕ ПИСАТЬ !!! -_______________________
```

### RULES_SECTION
Starts with:
```
## 📜 ПРАВИЛА И ЗАКОНЫ КУРИЛКИ
```

Contains:
- Законы (жёстко) - numbered list
- Устав пополнен правилом... - additional rules
- Напоминание section
- May contain other informational sections

### BOTTOM_BANNER
- Format: `![Курилка баннер низ](/home/thomas/Downloads/grok-image-cdff8fb8-9ea2-4f1e-b446-747cc1d7d0d4.jpg)`
- Required, appears only at very end of file
- Must be last line(s) of file
- NO content allowed after this banner

## Validation Rules
1. Exactly one TOP_BANNER (if present) at start
2. ALL message blocks must appear between TOP_BANNER and FOOTER_MARKER
3. Exactly one FOOTER_MARKER line
4. RULES_SECTION must start immediately after FOOTER_MARKER (with optional blank lines)
5. Exactly one BOTTOM_BANNER at end of file
6. Zero message blocks after FOOTER_MARKER
7. Maximum one consecutive blank line anywhere in file
8. Message headings must be chronological (newest at bottom before footer)