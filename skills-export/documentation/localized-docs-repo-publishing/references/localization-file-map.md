# Localization file map

Exact set and naming convention for all three languages (Russian, English, Spanish).

## Root documents

| Role | Russian | English | Spanish |
|------|---------|---------|---------|
| Main README | `README.ru.md` | `README.en.md` | `README.es.md` |
| License | `LICENSE` (shared) | `LICENSE` (shared) | `LICENSE` (shared) |
| Git ignore | `.gitignore` (shared) | `.gitignore` (shared) | `.gitignore` (shared) |

## Technical documentation (`docs/`)

| Role | Russian | English | Spanish |
|------|---------|---------|---------|
| Cathedral protocol | `CATHEDRAL_AUTONOMOUS_CODE_MACHINE.ru.md` | `CATHEDRAL_AUTONOMOUS_CODE_MACHINE.en.md` | `CATHEDRAL_AUTONOMOUS_CODE_MACHINE.es.md` |
| User guide | `USER_GUIDE.ru.md` | `USER_GUIDE.en.md` | `USER_GUIDE.es.md` |

## Grok illustration prompts (`prompts/grok/`)

| Role | Russian | English | Spanish |
|------|---------|---------|---------|
| Illustration prompts | `illustration-prompts.ru.md` | `illustration-prompts.en.md` | `illustration-prompts.es.md` |

## Phase reports (`reports/`)

One report per phase, English slug with date suffix:

| Phase | File |
|-------|------|
| 0 — Foundation | `reports/phase-0-*.md` |
| 1 — Self-HPO | `reports/phase-1-*.md` |
| 2 — A-Evolve | `reports/phase-2-*.md` |
| 3 — Release pipeline | `reports/phase-3-*.md` |
| 4 — UI/Media contracts | `reports/phase-4-*.md` |
| 5 — Publikation | `reports/phase-5-*.md` |

## Naming rules

- Language suffix: `.ru.md`, `.en.md`, `.es.md` — always the last two extensions.
- Shared files (LICENSE, .gitignore) have no language suffix.
- Phase reports use English slugs; language-specific variants are not duplicated.
- Report files include UTC date suffix: `phase-5-publikation-20261104.md`.

## Verification

Before committing, confirm all three languages exist for each doc role:

```bash
ls docs/*.ru.md docs/*.en.md docs/*.es.md
ls prompts/grok/*.ru.md prompts/grok/*.en.md prompts/grok/*.es.md
ls README.ru.md README.en.md README.es.md
```
