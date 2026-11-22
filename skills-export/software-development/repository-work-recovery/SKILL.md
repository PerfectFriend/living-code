---
name: repository-work-recovery
description: "Adopt uncommitted or diverged repo work safely."
trigger: "Use when uncommitted changes, diverged branches, or a rebuilt machine leave work that must be audited and adopted rather than trusted or discarded."
version: 1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - git
      - code-recovery
      - code-review
      - configuration
    related_skills:
      - refactoring-practices
      - requesting-code-review
---

# Repository Work Recovery

## When to Use
- A machine was rebuilt or reinstalled and a repo has leftover dirty state.
- `git log HEAD..<other-ref>` is non-empty and that work looks finished.
- A history rewrite (filter-repo, filter-branch, force-push) is planned while
  the tree is dirty or refs have diverged.
- The user says "use whatever useful you see in the uncommitted branches".
- A branch's tip contains secrets, keys, or credential dumps.

Not for: first-time setup, ordinary feature work, or routine merge-conflict
resolution — all of those have their own skills.

## Overview
Work found in a dirty tree, on a branch the current one never received, or in
history about to be rewritten was written against a codebase that has since
moved. Treat it as **untrusted input, not as finished work**. The job is to
find out what is still true, keep what is salvageable, and never lose the rest
in the act of cleaning up.

Triggers: a machine was rebuilt/reinstalled, a repo has branches ahead of
HEAD, a tree is dirty before a history rewrite, or the user says "use whatever
useful you see in the uncommitted branches".

## Procedure

### 1. Inventory before touching anything
```bash
git status --porcelain | sort -k2          # what's dirty, and how much
git rev-list --count <other-ref>..HEAD     # am I ahead or behind
git rev-list --count HEAD..<other-ref>     # what lives only on the other ref
git log --oneline HEAD..<other-ref>        # name that work before touching it
```
Sort dirty files by mtime to separate recent edits from pre-existing ones:
```bash
git status --porcelain | awk '{print $2}' | while read f; do
  [ -f "$f" ] && printf "%s  %s\n" "$(date -r "$f" '+%m-%d %H:%M')" "$f"
done | sort
```
Ownership matters: files that predate the current session are often the user's
own in-progress work, not agent output. Committing them silently is a change
they did not ask for; discarding them destroys work.

### 2. Check what is actually at stake before rewriting history
```bash
git ls-tree -r --name-only <ref> | grep -iE 'pem$|\.env$|keys/|secret'
git log --oneline --all -- keys/            # when did they enter history
```
A secret in the tip of a remote is the urgent case; a secret reachable only
from a local ref is not. Say which one you found — conflating them sends the
user chasing a leak that never happened.

### 3. Preserve first, always
Before any rewrite, push, or `filter-repo`:
- commit the verified work, or `git stash` it;
- create a backup remote on external/local storage (`git init --bare` +
  `git push backup --all`) so diverged refs survive a force operation;
- write a bundle (`git bundle create <name>.bundle <branch>`) when the repo is
  large or a bundle is easier to hand over than a bare repo.
```bash
git push --dry-run <remote> <branch>     # confirm authority BEFORE real push
```
A `403` here is an auth/ownership problem, not a problem with the changes.
Report it and stop; do not switch remotes to force it through.

### 3a. Verify a push by tree SHA, not by the signals that lie

`git push` returning 0 means the objects were accepted, not that the tree is
what you think. Three signals mislead in this order:

| Signal | Why it lies |
|---|---|
| `gh api .../repos --jq .size` | Index is recomputed lazily — reads `0 KB` on a successful push |
| `len(tree)` from the git tree API | Returns only the **top level**; folders count as one entry. A 371-file repo reads as 48. `truncated: true` is in the response — read it |
| wall-clock time of the push | Fast is normal for a small repo; slowness means nothing either way |

The authoritative check is the **tree object SHA**, which is content-addressed
and must be identical on both sides:

```bash
git rev-parse HEAD^{tree}
gh api repos/<owner>/<repo>/git/trees/<branch> --jq '.tree.sha'
```

Equal SHAs prove the content is identical, full stop — do this first and the
rest becomes optional. To enumerate files, walk the tree **recursively and
accumulate the path prefix**, since child entries carry only their own segment:

```bash
def walk(sha, prefix=""):
    for e in tree(sha)["tree"]:
        p = prefix + e["path"]
        walk(e["sha"], p + "/") if e["type"] == "tree" else paths.append(p)
```

Dropping the prefix makes files appear missing from two different directories at
once, which reads as real data loss and is not.

**Report a false alarm loudly.** If you told the user files were missing and
then found they were not, say so explicitly and name why you were wrong. A
counted discrepancy is a claim about their work; retracting it silently leaves
a wrong number in their head.

### 4. Audit recovered code against the current codebase
This is the step that matters. Code recovered from a stale branch will not
run just because it once did. For each file, verify every external name it
touches still exists **as named**:
- ports/hosts/base URLs → see the config-drift rule below;
- localStorage/cookie/session keys → the exact string, not the plausible one;
- API client methods → does the method exist on the class, or did it get
  refactored to a named helper that already returns unwrapped data?
- response fields → does the field exist in the *backend* schema, or only in a
  stale frontend type? A field in neither renders a permanent placeholder.

Then build. A recovered file that references a method that never existed
surfaces as a type error only if types are checked — run the real build, not
just a bundler (esbuild skips typechecking).

Full checklist: `references/recovered-code-audit.md`.

### 5. Reconnect, don't just restore
Recovered UI is usually orphaned: the integration point was the part that got
lost. After installing the file, wire it up — route, import, the parent that
used to render it — and give the new surface i18n keys in every locale.
Re-run the key-parity check; a page that renders raw keys is not finished.

### 6. Verify, then commit, then report
Run the project's real gates (tests, typecheck, build) after the whole batch,
not per file. Report what is verified, what is assumed, and what could not be
checked.

### 7. When asked how much work remains, answer with a verified count
An audit question ("how much is left?") is answered by *measuring*, not by
recalling the last session's impressions. Re-run the checks. Give a per-layer
table, separate "bugs found and fixed" from "design debt noticed", and say
plainly when the answer is "not much — the remaining item is a refactor, not
a defect".

Counts you publish become the user's plan, so a number you have not
re-verified is worse than no number: if a first pass produces a surprising
figure, verify a sample by hand before reporting it, and say so when the
first pass was wrong. Overstating a defect count sends the user chasing
problems that do not exist and erodes trust in the rest of the report.

## Pitfalls

- **Ask what rotation would actually cost before arguing for it.** Users
  often pre-empt the advice with "no rotation, just remove the files from
  GitHub" — and for some secret classes they are right. Judge per secret, not
  per incident:
  - *Locally generated signing keys* (JWT private keys, certs) — rotation is
    free. Reissue in a minute; deleting the file from the tip genuinely
    removes the exposure. Agree with the user here.
  - *Third-party device credentials* (Tuya `local_key`, cloud API tokens) —
    rotation needs physical access to the device or a vendor console. Deleting
    the file leaves a still-valid credential in the wild; that one is worth
    pushing back on.
  Say which class each finding is. Treating "no rotation" as gospel strands a
  live device key; treating it as forbidden over-rotates a key that cost
  nothing to reissue.

- **Distinguish "deleted from the tip" from "gone from history".** A removal
  commit hides the file in the newest snapshot but leaves it readable at the
  old commit, and `git show <old>:<path>` still prints it. Purging it means
  rewriting history and force-pushing every ref, which is why the preflight
  in step 3 runs first. State plainly which of the two you achieved.

- **A value duplicated across config surfaces drifts, and drift fails
  silently.** No build error, no traceback — just a caller talking to a port
  nothing binds, writing nowhere, forever. Derive instead of retyping:
  `BASE = f"http://localhost:{settings.port}/api/v1"`. When a port genuinely
  changes, sweep every surface or the system stays half-migrated:
  ```bash
  grep -rn 'OLD_PORT' --include='*.py' --include='*.ts' --include='*.tsx' \
    --include='*.yml' --include='*.conf' --include='Dockerfile*' --include='Makefile' .
  ```
  Cover: settings default, CORS list, launchers, Makefile, Dockerfile (EXPOSE
  + HEALTHCHECK + CMD), compose port mapping, every nginx upstream, every
  `.env.example`, and the frontend client fallback.

- **Do not sweep unrelated values out of caution.** When unifying one port,
  adjacent ports belonging to other services (a UI dev server, its proxy) stay
  put. Grep them first and confirm which component owns each before editing.

- **Check which env file actually feeds a setting before trusting either.**
  Two `.env` files in one repo is the norm; the service-level one usually wins
  and the root one is a decoy. Confirm by evaluating the settings object, not
  by reading a file.

- **`git status` untracked-and-unignored is one `git add .` from publishing.**
  Glob blind spots are real: `*.db` does not match `foo.db.bak_migrate`, and
  archives/keys are often unlisted. Verify rather than assume:
  ```bash
  git check-ignore -v <file>      # must print a matching rule, else it is exposed
  ```

- **A secret in a local-only ref is not a published leak.** Check reachability
  per ref before escalating urgency:
  ```bash
  for r in <refs>; do git merge-base --is-ancestor <bad-commit> "$r" \
    && echo "$r EXPOSED" || echo "$r clean"; done
  ```

- **A `--mirror`/force push to a remote you cannot write is not a workaround.**
  When the intended remote rejects with `403`, the answer is a new repo under
  an account you own, or the external disk — and say which you did. Creating a
  replacement repo is fine; *silently repointing an existing remote* is not,
  because it changes where the user's next `git push` lands.

- **When a branch changes tracking remotes, tell the user which remote
  `git push` will now use.** After a push with `-u`, the branch tracks the new
  remote and every subsequent bare `git push` follows it. This is a silent
  change to their muscle-memory workflow. Report dead remotes (pointing at
  unmounted or missing paths) rather than leaving them to be discovered.

- **Read the first build error, not the last.** One bad automated edit that
  slices an existing function in half produces a cascade of "cannot find name
  X" from a single real mistake. Fix the root and the rest disappear.

- **A tree that moves between two reads has a live writer, and it owns those
  files.** `git status` is a snapshot, not a state: a second agent session, a
  cron worker, or another window of the user's can commit the files you were
  about to inspect. Hash the files and their mtimes, wait a minute, verify — if
  HEAD or a hash moved, stop writing to those paths, identify the other worker
  (`session_search()` with no arguments lists recent sessions with their titles
  and last-active times), and take a non-overlapping strip (push, CI, a probe,
  review) or report and hand the strip back. Reporting "the tree is clean, the
  work is committed" from a measurement taken minutes ago tells the user
  something that is no longer true.

- **Never `git add -A` when the sprint contains several logical commits.** A blanket add stages every unrelated change in the tree and lets ONE commit carry work that has nothing to do with its message — the history then misstates what changed and nobody can split it afterwards. Stage explicit paths per task and read `git status --short` before every commit.

- **A commit pushed under the wrong message is repairable — rewrite it instead of leaving it.** `git reset --soft <base>` keeps the tree intact, re-commit the same content as several correct commits with explicit paths, then `git push --force-with-lease origin HEAD:<branch>`; `--force-with-lease` refuses the push when the remote moved since your last fetch, so a concurrent upload is not silently overwritten. Before rewriting, confirm the mis-attributed commit contains ONLY your files (`git show --stat <sha> --name-only`) — if it also swept up earlier work, split it by path so that work keeps its own message.

- **The script you ran may not be the script you wrote.** A file write that is REFUSED (target exists and you have not read it) leaves the OLD file in place, so running that path executes stale commands — a leftover commit helper can commit the current work under an old message and push it. When a write is refused, do NOT run the path: write to a new unique name, or read the existing file first and decide deliberately. Give every per-task helper a unique name (e.g. `w3_rewrite_33.sh`) instead of a generic `commit.sh`.

- **Do not launder the user's uncommitted work into your own commit silently.**
  Separate them by mtime, say what you found, and let the user decide what gets
  committed under whose message.

## References
- `references/recovered-code-audit.md` -- point-by-point audit of code adopted
  from diverged branches or a stale dirty tree.
- `references/dead-ui-affordances.md` -- finding buttons/handlers that exist
  but lead nowhere, without drowning the report in false positives.
