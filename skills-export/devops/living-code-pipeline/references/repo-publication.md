# Living Code Protocol Repository Publication

Detailed procedure for publishing the Living Code Protocol repository on GitHub.

## Cross-session contamination check
- Grep all files for references to other sessions/projects (`NeXXus-Node`, `Nexus Node`, wrong remote URLs).
- Replace foreign remote URLs with `https://github.com/PerfectFriend/living-code-protocol.git`.
- **Verify `git remote -v` before every push.** Never push Living Code files to NeXXus-Node or vice versa.

## Three-language documentation set
- `README.ru.md`, `README.en.md`, `README.es.md` — identical structure, badges, architecture, quick start, contributing, license, acknowledgments.
- `docs/CATHEDRAL_AUTONOMOUS_CODE_MACHINE.{ru,en,es}.md` — full technical documentation.
- `docs/USER_GUIDE.{ru,en,es}.md` — practical user guide.
- Every language variant must have every section present in the others.

## Grok illustrations folder
- `images/README.md` — image structure (banner-main, banner-footer, phase-0 through phase-5, receipt-log).
- `prompts/grok/illustration-prompts.{ru,en,es}.md` — 9 prompts, cyberpunk + Van Gogh + Gaudi style.

## `.gitignore` for Living Code Protocol
- Include: `orchestration/` scripts.
- Exclude: `Projects/*/`, `CompleteProjects/`, `*.apk`, `*.aab`, `.hermes/`, `__pycache__/`, `node_modules/`, `.env`, `*.key`, `*.pem`, IDE dirs, logs, scratch.
- Large binaries in `~/apkexport`, never in the repo.

## Remote setup
- Remove stale remote: `git remote remove origin`.
- Add: `origin = https://github.com/PerfectFriend/living-code-protocol.git`.
- Verify: `git remote -v`.

## README-driven file placement
- Every file added must live where README.md describes it.
- No flat files in root if README puts them in `orchestration/scripts/` or `orchestration/bin/`.
- Verify: `git ls-tree --name-only -r HEAD` compared against README.md references.
- Fix mismatches before pushing.

## Staging protocol files
- Stage: READMEs, LICENSE, `.gitignore`, `docs/`, `prompts/grok/`, `images/`, `reports/phase-*.md`, `reports/super-supervisor-*.md`.
- `orchestration/` is a nested git repo — `git add orchestration/` creates a gitlink. Workaround:
  1. `mv orchestration/.git orchestration/.git.bak`
  2. `git add -f orchestration/scripts/*.py orchestration/bin/*.sh`
  3. `mv orchestration/.git.bak orchestration/.git`
- Add individual scripts: check_roster.py, meta_evolver.py, media_contract.py, release_project.py, wrapper_super_supervisor.sh, supervisor_cron.py, verify.sh.
- Do NOT stage: `Projects/`, `artifacts/`, `events/`, `textbook/`, `knowledge-base/`, `nodes/`, `cache/` (runtime artifacts).
- Use `git add -f` for files blocked by `.gitignore` that belong in the protocol repo.

## Push
- `git fetch origin`, then `git rebase origin/main` if remote has new commits.
- Corrupted ref: delete broken ref file from `.git/refs/remotes/origin/` and retry.
- `git push -u origin main` (or `--force` only with owner approval for intentionally superseded state).

## Public mirror when GitHub Push Protection blocks the push

Push Protection (`GH013: Push cannot contain secrets`) rejects any push whose *history* contains a secret, so a mirror repo cloned from a long-lived private repo can be unpushable — force-push included. Publish a squashed snapshot instead:

```bash
tmp=~/.hermes/cache/scratch/<mirror>-public && rm -rf "$tmp" && mkdir -p "$tmp"
git archive HEAD | tar -x -C "$tmp"          # current tree only, no history
rm -rf "$tmp/<secret-bearing-dir>"            # e.g. a skills export carrying live tokens
cd "$tmp" && git init -q && git remote add protocol <remote-url>
printf '# Public mirror\n\nSquashed snapshot; <secret-bearing-dir> excluded.\n' > PUBLIC_MIRROR.md
git add -A && git -c user.name=... -c user.email=... commit -q -m "snapshot"
git push -f protocol HEAD:main
git ls-remote protocol main                   # proof: remote head moved
```

Rules: scan the *current* tree for token patterns before publishing (`git grep -lIE "bot-token|ghp_|gho_|sk-"`), exclude anything that matches, and state in the mirror README what was excluded and why. Re-run the same snapshot procedure on each protocol release; the mirror is a publication artifact, not a second repository with history.

## Pitfalls
- **README mismatch**: repo contents don't match README.md → user treats it as sabotage.
- **Force-push to wrong remote**: verify `git remote -v` and `git log --oneline origin/main -1` after fetch.
- **Corrupted remote ref**: `bad object refs/remotes/origin/main.bak.bak.bak` → delete the broken ref file directly.
- **Missing language variant**: all three READMEs and all three docs files must exist together.
- **gitignore blocks protocol files**: use `git add -f` to force-add when needed.