# Autonomous agents writing marker text into the wrong files

## The mechanism

Agents in long-running swarms mark files they touched by prepending a status line
(`# HOT`, `# COLD`, similar). Applied to a file that is *not* a document — a JSON state
manifest, a `.git` ref file, a lock — the marker is not cosmetic, it is corruption:

- JSON manifests stop parsing (`json.load` fails, downstream tools silently skip the project).
- `.git/refs/...` files become invalid refs: `git gc` reports
  `fatal: bad object refs/heads/<name>.bak`, and `git remote rename` can abort mid-operation.
- Repos accumulate commits whose only subject is cleaning exactly this up.

## Detect

- `git show-ref`, then `git cat-file -e <sha>` per ref: refs whose object is missing are dead
  refs, typically leftovers named `*.bak`, `*.bak.bak`.
- Read the ref files directly (`cat .git/refs/heads/*`): a valid one holds 40 hex chars;
  anything else (a comment, a word) is a corrupted ref.
- For manifests: parse every `STATE.json`/`*.json` the pipeline touches and report failures
  instead of trusting "the agent said it updated it".

## Repair (git)

1. Snapshot first: `cp -r .git/refs /tmp/refs-backup-$(date +%s)`.
2. Confirm the real branch is intact (`git rev-parse HEAD`, `git log --oneline -1`).
3. Delete only the stale duplicate refs (`git update-ref -d refs/heads/<name>.bak`, remove
   corrupt loose ref files), then `git gc --prune=now` and check `git count-objects -vH`.
4. Empty-directory junk re-accumulates as loose objects; a repo can carry hundreds of MB of
   prunable garbage while the useful pack is a few MB — `size-pack` is the number that matters.

## Prevent

- Marker/status writes must be constrained to designated state files; validate the target
  (path allowlist, extension, and parse-check after write) before writing.
- Grep the pipeline for marker writers (`open(...,'w')`, `sed -i`, `>>`) and make sure none of
  them can be pointed at `.git/**`, `*.json`, or the cron registry.
- Treat "agent updated the manifest" as unverified until the file parses.
