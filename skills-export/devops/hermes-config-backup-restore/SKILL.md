---
name: hermes-config-backup-restore
description: Back up or restore Hermes config, crons, and skills.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [backup, restore, disaster-recovery, cron, git]
    related_skills: [hermes-agent, github-repo-management]
---

# Hermes config backup & restore

Making a Hermes install survive a wipe: what to copy, where it must live so a reinstall
cannot destroy it, and how to bring it back without firing anything.

## When to use

- "найди бэкап и вытащи скиллы/кроны", "восстанови конфиг", потеря конфига или кронов
- Setting up the standing safety net (repo + nightly export + external disk)
- Any restore after reinstall, disk loss, or a config wipe

## Inventory — what has to survive

| Item | Path | Notes |
|---|---|---|
| Skills | `~/.hermes/skills/` | 1000+ dirs; copy verbatim |
| Cron registry | `~/.hermes/cron/jobs.json` | the **only** store; there is no `hermes cron export` |
| Agent config | `~/.hermes/config.yaml` | grep it for secrets before publishing |
| **Job scripts** | `~/.hermes/scripts/` | most fragile thing in the install — see rule 1 |
| Secrets | `~/.hermes/auth.json` + `env:` vars | never in git |

## Rules

1. **Keep job scripts in a git repo and make `~/.hermes/scripts` a symlink to it.**
   `--script` is resolved relative to `~/.hermes/scripts` (subpaths are fine; an absolute
   path or a command string like `python /path/x.py` is rejected with `Script not found`),
   and a reinstall wipes that directory — which is how a whole agent scheduler disappears
   in one step. The symlink satisfies the CLI's constraint *and* puts the files in git:
   `ln -s ~/project/orchestration/scripts ~/.hermes/scripts`.
   Verify a job still resolves its script after the swap (`hermes cron edit <id> --script <name>`).

2. **The cron registry is a plain JSON file.** Backup is `cp ~/.hermes/cron/jobs.json <repo>/jobs/`;
   restore is copying it back. When writing jobs.json by hand, clone the field shape of an
   existing job rather than inventing keys.

3. **Restore always lands paused.** Force every job `enabled=false`, `state="paused"`,
   `next_run_at=None` before the scheduler ever sees the file, then enable in stages
   (infrastructure → one project's chain → the rest). New jobs can be created straight to
   that state with `hermes cron create ... --paused --paused-reason "..."`.

4. **Every job needs `model` AND `provider` explicitly, plus `--pin`** — with only one of
   them (or neither) the job silently lands in drift-skip (`global inference config drifted`)
   and never does its work.

5. **Redaction belongs inside the backup script, not in a one-off cleanup.** Skills that
   document key handling (`repair-api-keys`, `*-api-key-rotation` and friends) embed **live**
   keys; every `rsync` of `~/.hermes/skills` re-publishes them. Replace long tokens only —
   `(nvapi-|sk-|gho_|ghp_|AIza|xai-)[A-Za-z0-9_-]{40,}` → `<REDACTED>` — so documentation
   placeholders (`sk-xxxx`) survive. Verify on the remote, not locally:
   `gh api -X GET search/code -f q='repo:OWNER/REPO nvapi-' --jq .total_count` → `0`.

6. **Check push permission before relying on a remote.** `gh api repos/OWNER/REPO --jq .permissions`
   returning `push:false` means it is read-only for this account (rename it `upstream` and stop
   treating it as the home). Create the real home under the authenticated account:
   `gh repo create OWNER/NAME --private --source=. --remote=origin --push`.

7. **External storage is a second target, never the only one.** Check the mount
   (`mountpoint -q /run/media/<user>/<label>`) and fall back to a rotating local tarball
   (keep ~7) when the disk is absent — a backup script that dies on a missing disk is worse
   than none, because cron then reports failure forever.

8. **Routine success should be silent; failure should be loud.** Run the export as a
   `--no-agent` script job with `--deliver local --failure-deliver telegram:...` so the
   channel carries incidents, not a nightly "everything is fine".

## Procedure: find the newest usable backup

1. Enumerate candidates by mtime (`search_files(target='files')` on the backup medium, newest first).
2. **Check that each candidate actually contains files.** A "recent copy" of a home directory
   is frequently a directory skeleton from an interrupted `cp -r`/`rsync --dirs` — zero files,
   right-looking tree. Probe one known file (a config, `jobs.json`, any `SKILL.md`) before
   believing the date.
3. Prefer the newest source that has content. When extracting skills over a live install use
   `rsync -a --ignore-existing` so newer local skills are not overwritten by older backup copies.
4. **Reconcile cron sets by job id, not by count.** Ids in `cron/output/<job_id>/` directories
   and `cron_<job_id>_<YYYYMMDD>_<HHMMSS>` session names are evidence of which jobs existed
   later than any `jobs.json` you hold; a set that differs by "−3 +6" is a newer generation, not noise.
5. If the sqlite state store is malformed (`database disk image is malformed`), don't fight it:
   `strings state.db > s.txt`, then regex for session names (run history per job) and for
   `cronjob list` dumps / `hermes cron create` command lines (definitions). Field alignment
   recovered this way is positional and can slip — label reconstructed fields as needing
   validation instead of presenting them as exact.
6. Verify the restore: `hermes cron list` → total == paused, zero scheduled, `Next run: None`
   everywhere; every job's `--script` resolves; no job missing model/provider.

## Procedure: stand up the standing safety net

1. Repo layout: `<project>/orchestration/{scripts,wrappers,jobs,hermes-config,bin,systemd}`
   plus `runtime/{journal,reports,state,metrics}`; git-init, `.gitignore` for build junk,
   `.venv`, `node_modules`, `auth.json`, `*.db`, binaries.
2. `scripts/backup-config.sh`: copy config + `cron/jobs.json` + `rsync` skills into the repo →
   redact → `git add/commit/push` → external disk or local tarball.
3. `bin/restore-config.sh`: skills → config (back up the old one) → jobs.json forced paused →
   ensure the `~/.hermes/scripts` symlink → print the manual tail (add provider keys, verify).
4. `bin/verify.sh`: per job check script existence, model+provider presence, workdir existence,
   hardcoded paths in prompts, and that `~/.hermes/scripts` is still a symlink.
5. Rehearse: clone the repo into a scratch dir and run `verify.sh` against it; then move
   `~/.hermes/{skills,cron/jobs.json}` aside, restore, and confirm everything comes back paused.

## Pitfalls

- **Empty directories are not tracked by git.** A repo can look complete while `scripts/`,
  `wrappers/`, `bin/` are absent in the clone. Put a real file (or `.gitkeep`) in each
  directory that matters before the first push.
- **Never `--delete` when restoring into `~/.hermes`** — a stale export would wipe newer live
  skills. `--delete` is only right when mirroring *into* the repo.
- **`git gc` failing with `fatal: bad object refs/heads/<name>.bak`** means an autonomous agent
  wrote marker text into a ref file. See `references/agent-marker-corruption.md`.
- **A green push is not a verified backup.** Compare `git rev-parse HEAD` with
  `git ls-remote origin main`, and count blobs through the trees API — the contents endpoint
  only lists top-level entries, so missing subdirectories look normal.

## References

- `references/cron-store-and-cli.md` — cron CLI surface, store fields, drift-skip, ticking
- `references/agent-marker-corruption.md` — marker text corrupting JSON/.git refs, and repair
