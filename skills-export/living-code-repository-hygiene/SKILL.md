---
name: living-code-repository-hygiene
version: 1.0
author: Hermes Agent
license: MIT
description: Use when cleaning a Living Code repo for GitHub display.
category: devops
metadata:
  hermes:
    tags:
      - living-code
      - repository-cleanup
      - github
      - gitignore
      - force-push
    related_skills:
      - github-auth
      - living-code-plan-implementation
      - graph-evolution-protocol
---

# Living Code Protocol Repository Hygiene

Class-level workflow for keeping the Living Code Protocol repository clean, protocol-only, and ready for public GitHub display. Covers README creation, artifact cleanup, `.gitignore` maintenance, and the force-push procedure after history rewriting.

## When to Use

Run this when the Living Code Protocol repository needs to be cleaned for public visibility: secret projects (ParanoidX, Cybertarot, etc.) or credential material have been committed, non-protocol directories (Projects/, CompleteProjects/, keys/) exist in the index, or the root English README needs to be created or refreshed.

## Always-on rules

1. **Never commit keys/, Projects/, CompleteProjects/, or any directory containing secret projects or credentials.** These live in separate repositories or locally only.
2. **README.md (English) at the repo root is GitHub's default display.** Always create or maintain it alongside the language variants (README.ru.md, README.es.md).
3. **Keep only base-protocol files in the index:** README*, LICENSE, .gitignore, docs/, images/, prompts/, reports/. Everything else is suspect.
4. **orchestration/ is typically a nested git repository.** Do not attempt to `git add` its contents as regular files; treat it as a submodule or leave it untracked.
5. **Force-push is required after cleanup.** Rewriting history (removing tracked files) cannot be fast-forwarded; fetch origin first, then push --force-with-lease.

## Procedure

### Step 1 — Create the root English README

Write `README.md` at the repository root in English. Include:

- Project identity and one-line description
- Badges (protocol, evolution version, documentation, license)
- About section with key features table
- Quick Start with install and first-phase commands
- System architecture diagram in markdown
- Documentation table linking ru/en/es variants
- Grok prompts section for illustrations
- Contributing, License, Acknowledgments sections
- **Banner image**: embed a banner from an external project (e.g. GodModeCoder) using `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/assets/<banner-file>.jpg`, wrapped in a link to that project's GitHub URL. Link to the source project in the About and Acknowledgments sections as well.

### Step 2 — Remove non-protocol artifacts from tracking

1. `git rm --cached -r .` — removes everything from the index while keeping working-tree files.
2. `git add` only the base-protocol files:
   - `git add README.md README.ru.md README.en.md README.es.md LICENSE .gitignore`
   - `git add docs/ prompts/grok/ images/`
   - `git add reports/` (phase reports only)
3. Do NOT add: `keys/`, `Projects/`, `CompleteProjects/`, `agents/`, `artifacts/`, `assets/`, `cache/`, `events/`, `knowledge-base/`, `logs/`, `nodes/`, `producer_work/`, `scripts/`, `state/`, `systemd/`, `tools/`, `wrappers/`, or any `PLAN.md`, `EVOLUTION_PLAN.md`, audit reports, professor reports, or temporary files.

### Step 3 — Update .gitignore

Rewrite `.gitignore` to permanently exclude non-protocol material:

- `keys/`, `*.key`, `*.pem`, `*.crt`, `.env`, `*.bak` — credentials
- `Projects/`, `CompleteProjects/`, `Project*/`, `Releases/` — secret projects
- `.hermes/`, `hermes_providers_addon.yaml` — Hermes environment
- `__pycache__/`, `*.pyc`, `node_modules/`, `target/`, `.dart_tool/` — compiled code
- `*.apk`, `*.aab` — binaries kept in `~/apkexport`, not the repo
- `.idea/`, `.vscode/` — IDE files
- `*.log`, `logs/` — logs
- `*.tmp`, `scratch/`, `.tmp/`, `temp_audit_note.sh`, `test_temp/`, `tmp/` — temporary files
- `vigiles-report.json`, `audit_*` — audit artifacts
- Root-level non-protocol files: `EVOLUTION_PLAN.md`, `PLAN.md`, `PLAN_PRODUCER.md`, `Status_Ispravlenij.md`, `lord_of_code.py`, `generate_music.py`, `get_red_topics.py`, `fix_git_markers.py`, `cron_commands.sh`, etc.
- Directories not part of base protocol: `agents/`, `artifacts/`, `assets/`, `cache/`, `cron/`, `dev/`, `events/`, `knowledge-base/`, `logs/`, `model_registry.local.json`, `nodes/`, `producer_work/`, `scripts/`, `state/`, `systemd/`, `tools/`, `wrappers/`

Keep `orchestration/`, `docs/`, `prompts/`, `images/`, `reports/` as protocol-owned.

### Step 4 — Commit and force-push

1. `git commit -m "refactor: Keep only base Living Code Protocol files; remove secret projects and unrelated artifacts"`
2. `git fetch origin` — get latest remote state to avoid stale-info rejection.
3. `git push --force-with-lease origin main` — force-push the cleaned history.

## Pitfalls

- **`git rm --cached -r .` then `git add` shows no new files in `git diff --cached --name-status | grep ^A`** if the re-added files are identical to HEAD. Verify with `git ls-tree --name-only HEAD` instead — the tree should list only protocol files.
- **Force-push rejected with "stale info"**: always `git fetch origin` before `git push --force-with-lease`. The remote may have advanced while you were cleaning locally.
- **Nested git repo in orchestration/**: `git add orchestration/` fails silently or records a gitlink. Leave orchestration/ untracked in the Living Code repo unless you explicitly intend it as a submodule.
- **Accidentally committing keys/**: if `keys/` was ever tracked, `git rm --cached -r keys/` is required even if it is now in `.gitignore` — `.gitignore` only prevents future tracking, it does not remove already-tracked files.
- **Do not use `git push --force` without `--with-lease`**: `--force-with-lease` aborts if the remote has commits you don't have locally, preventing accidental overwrites of others' work.

## Publishing to a public mirror: push protection and clean snapshots

GitHub Push Protection rejects any push whose **history or current tree** contains secrets: `GH013 ... Push cannot contain secrets`. Rewriting history is neither required nor safe here — publish a clean snapshot instead.

Procedure:
1. Scan the tree before publishing: `git grep -lIE "[0-9]{8,10}:[A-Za-z0-9_-]{35}|ghp_[A-Za-z0-9]{36}|gho_[A-Za-z0-9]{36}|sk-[A-Za-z0-9]{40}" HEAD` — every match is excluded from the snapshot (in Living Code it is `skills-export/`, which carries live keys).
2. Build the snapshot outside the working repository: `git archive HEAD | tar -x -C <tmp>`, delete the secret-bearing directories from it, then `git init`, one commit, `git remote add <name> <public-url>`, `git push -f <name> HEAD:main`.
3. Add a short `PUBLIC_MIRROR.md` at the snapshot root: what it is, which commit it was built from, why it has no history, which directories were excluded.
4. Verify with `git ls-remote <name> main` — the hash must match the local snapshot commit.

Pitfalls:
- `--force-with-lease` does NOT help against push protection: the lease checks history divergence, while protection scans content for secrets.
- A public mirror with an older unrelated snapshot on `main` is normal: the snapshot replaces it with one clean commit.
- A public repo's history is effectively permanent — anything published (including a file that later looks harmless) stays retrievable.
- Multi-account GitHub: the active `gh` account may not be the owner of the canonical private repo. Switch, push, switch back: `gh auth switch --user <other>` → `git push <remote> HEAD:main` → `gh auth switch --user <primary>`. Check access with `gh api repos/<owner>/<repo> --jq .full_name`.

## Verification

After the push, confirm:

- `git ls-tree --name-only HEAD` lists only `.gitignore`, `LICENSE`, `README*.md`, `docs`, `images`, `prompts`, `reports`.
- No `Projects/`, `CompleteProjects/`, `keys/`, or secret project names appear in the tree.
- The repository is public on GitHub and `README.md` renders as the default page.

## Related

- `github-auth` — for GitHub authentication setup before pushing.
- `living-code-plan-implementation` — for implementing evolution phases after the repo is clean.
- `graph-evolution-protocol` — for the protocol evolution graph itself.