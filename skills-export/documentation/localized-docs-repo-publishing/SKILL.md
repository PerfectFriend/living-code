---
name: localized-docs-repo-publishing
description: "Publish localized documentation repositories on GitHub."
trigger: "Use when shipping a project's docs to GitHub: README, technical docs, user guides, illustration prompts, LICENSE, .gitignore — all in 2+ languages — then committing and pushing."
version: 1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - documentation
      - localization
      - github-publish
      - multi-language
      - grok-prompts
    related_skills:
      - github-repo-management
      - github-auth
---

# Localized Documentation Repository Publishing

Create a clean, beautiful, fully localized docs repository and push it to GitHub. Every language is a first-class file, not an afterthought.

## When to Use

Ship docs to GitHub in multiple languages: README, technical docs, user guides, Grok illustration prompts, LICENSE, .gitignore. Then commit, add remote, push, and verify by tree SHA.

## Always-on rules

- **Three languages minimum**: Russian, English, Spanish. Every doc file exists as `<name>.ru.md`, `<name>.en.md`, `<name>.es.md`. Never ship only one language.
- **Beauty first**: badges, tables, emojis, clear headings, concise prose. The repo must look intentional, not dumped.
- **Comment thoroughly**: every script and config file carries enough comments that an unfamiliar coder can follow it without asking.
- **No secrets in the repo**: API keys, tokens, passwords never land in committed files. Use `.gitignore` and `LICENSE`; never commit `.env`.
- **Grok prompts adapted from reference**: illustration prompts for Grok (xAI) are derived from a reference repo (e.g. GodModeCoder banner prompts), rewritten per phase with consistent style language.
- **License file included**: MIT `LICENSE` at repo root.
- **.gitignore excludes binaries and local env**: `*.apk`, `*.aab`, `.env`, `__pycache__/`, `node_modules/`, `.hermes/`, IDE dirs.

## Procedure

### 1. Scaffold the file tree

Create files in this order:

```
repo-root/
├── README.ru.md / README.en.md / README.es.md
├── LICENSE
├── .gitignore
├── docs/
│   ├── TECH_DOC.ru.md / TECH_DOC.en.md / TECH_DOC.es.md
│   └── USER_GUIDE.ru.md / USER_GUIDE.en.md / USER_GUIDE.es.md
├── prompts/
│   └── grok/
│       ├── illustration-prompts.ru.md
│       ├── illustration-prompts.en.md
│       └── illustration-prompts.es.md
└── reports/
    ├── phase-0-*.md … phase-5-*.md
```

### 2. Write README per language

Each language file includes (in that language):

1. Title badge row (build status, license, language tags)
2. One-line project purpose
3. Architecture diagram description (text or link)
4. Quick start (3–5 commands)
5. File tree overview
6. Phase table with status emojis ✅/⏳/❌
7. Links to docs in all three languages
8. "Сделано с любовью / Made with love / Hecho con amor" footer

Do not translate word-for-word; localize tone per language.

### 2b. Single-file variant — one `README.md` carrying three languages

Required when the README is rendered by a platform that shows only `README.md`
(crates.io / docs.rs crate pages, a GitHub landing page) or when the user asks for
one beautiful file with a language switcher:

- One `README.md`, three complete sections in order: `# Русский` → `# English` → `# Español`,
  each anchored (`#ru`, `#en`, `#es`), with a switcher line at the top:
  `[RU](#ru) · [EN](#en) · [ES](#es)`.
- Every section is FULL — no "see the English section" stubs and no truncated
  quick-start in one language. The switcher is navigation, not an excuse to skip
  translation; a language block that only says "same as above" is a defect.
- Each language section repeats the badge row, one-line purpose, quick start (3–5
  commands), a status/verification table and the closing footer — the reader must
  never scroll across languages to learn how to install the thing.
- Keep ONE source of truth: the repository file is `README.md`; do not additionally
  ship `README.ru.md` / `README.en.md` / `README.es.md` with the same content — two
  copies drift and the landing page renders only one of them.
- After publishing, the README inside the artifact must be byte-identical to the
  repo copy: download the package and compare the README hash (`sha256sum`), because
  the registry renders the packaged copy, not the repository one.

### 3. Write technical documentation

One file per language covering: protocol overview, architecture, roles, evolution plan, Self-HPO cycle, release pipeline, media contracts, cloning to new host, news search, Telegram reporting.

### 4. Write user guide per language

One file per language covering: first launch, cron usage, verdicts (Владыка/审查官), releasing projects, MEDIA reports, adding codeers, updating prompts, troubleshooting.

### 5. Write Grok illustration prompts per language

One prompt per phase + banner + footer + receipt log. Consistent style language across languages: cyberpunk + Van Gogh + Gaudi, neon typography, cosmic swirls, 8k, octane render. Each prompt names the phase it illustrates and where the image is used.

### 6. Write LICENSE and .gitignore

MIT `LICENSE` with current year and copyright holder. `.gitignore` covering Python, Node, Go, Rust, Flutter, OS files, env/secrets, logs, APKs, IDE dirs.

### 7. Stage and commit

```bash
git add README.ru.md README.en.md README.es.md LICENSE docs/ prompts/grok/ reports/
git commit -m "docs: Phase N Lokalisation — beautiful repo with full localization"
```

Commit message convention: `docs: <scope> — <one-line summary>`

### 8. Add remote and push

```bash
git remote add origin https://github.com/<owner>/<repo>.git
git fetch origin
# If remote has work: git rebase origin/main
# If remote refs are corrupted (broken refs/remotes/origin/*.bak):
#   rm .git/refs/remotes/origin/<bad-ref>
#   git fetch origin <branch>
# Then:
git push -u origin main
```

Large repos (>100k lines): the push may take minutes. Do not kill it; poll `ps aux | grep "git push"` until it exits.

### 9. Verify

After push, confirm tree SHA matches:

```bash
git rev-parse HEAD^{tree}
gh api repos/<owner>/<repo>/git/trees/main --jq '.tree.sha'
```

Equal SHAs = content identical. Report this to the user, not just "push done."

## Pitfalls

- **A `--force` push rewrites remote history.** Only force-push when you own the repo and have verified the local tree is complete. Announce it before running.
- **Corrupted remote ref `refs/remotes/origin/main.bak.bak.bak`** blocks `git fetch`. Delete the bad ref file under `.git/refs/remotes/origin/`, then `git fetch origin <branch>` again. Do not `git rebase` while a broken ref exists.
- **Untracked files in the working tree block `git rebase --abort`.** Remove stray untracked files (`nodes/totomoto.json`, etc.) before aborting a rebase, or the abort fails and leaves the tree mid-rewrite.
- **A `.gitignore` that excludes `orchestration/` or `Projects/` hides agent scripts.** Verify what you actually want in the repo before committing; use `git add -f` only for files you intentionally include despite `.gitignore`.
- **Pushing 140k+ lines times out at default 120s.** Run with `timeout=600` or `background=true` + `notify=true`; poll until completion. A silent exit code 0 does not prove the tree landed — verify by tree SHA.
- **Translating docs word-for-word produces awkward Spanish/Russian.** Localize phrasing per language; a footer that works in English does not work in Spanish.

## References

- `references/localization-file-map.md` — the exact file set and naming convention for all three languages.
- `references/grok-prompt-style.md` — the consistent style language used across all illustration prompts (cyberpunk + Van Gogh + Gaudi).
