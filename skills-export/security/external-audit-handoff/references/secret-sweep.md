# Secret sweep, squash artifact, tree-hygiene gate

Recipes for `external-audit-handoff`. All commands run from the repo root.

## 1. Tree sweep by magic bytes (tracked files only)

Text grep misses binary key-value stores: redb/leveldb/sqlite keep key material
(e.g. a BIP39 mnemonic) in cleartext inside the file, so `grep` reports "clean"
while the file leaks it.

```bash
# tracked files with magic 'redb' (hex 72656462) / sqlite / leveldb
git ls-files -z | while IFS= read -r -d '' f; do
  [ -f "$f" ] || continue
  m=$(head -c 4 "$f" 2>/dev/null | od -An -tx1 | tr -d ' \n')
  case "$m" in
    72656462) echo "redb:    $f" ;;
    53514c69) echo "sqlite:  $f" ;;
    6c657665) echo "leveldb: $f" ;;
  esac
done
```

Same check over the working tree (untracked too) — the leak may exist only locally:

```bash
find . -type f -not -path './.git/*' -not -path '*/target/*' -not -path '*/node_modules/*' \
  -exec sh -c 'm=$(head -c 4 "$1" | od -An -tx1 | tr -d " \n"); case "$m" in 72656462|53514c69) echo "$1";; esac' _ {} \;
```

**Name heuristic:** a data file whose name equals a CLI command (`doctor`, `light`,
`update`, `--help`) means the program created a store named after an argument —
that is a dispatcher bug, and every such file is a leak candidate.

## 2. Classify secret classes across ALL revisions

```bash
git grep -IlE 'ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|BEGIN RSA PRIVATE KEY|BEGIN OPENSSH PRIVATE KEY|xox[baprs]-[A-Za-z0-9-]{10,}|(bot)?[0-9]{8,10}:AA[A-Za-z0-9_-]{30,}' \
  $(git rev-list <ref>) | sed 's/^[0-9a-f]*://' | sort -u
```

- Match the **value shape**, not the pattern name: a DEP doc that mentions
  `ghp_xxxx` as a placeholder is not a hit.
- Telegram bot tokens appear BOTH as `<id>:<token>` and as `bot<id>:<token>`
  (inside `https://api.telegram.org/bot<id>/...` URLs). A pattern anchored with
  `\b` before the digits (`\b[0-9]{8,10}:`) silently misses the `bot`-prefixed
  form — `t` and a digit are both word chars, so there is no word boundary.
  Write the optional prefix explicitly: `(bot)?[0-9]{8,10}:AA...`.
- Write gate-script patterns with literal character classes and full dashed
  markers (`sk-[A-Za-z0-9]{20,}`, `-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----`):
  the bracket right after the literal prefix breaks the regex's match on its
  own source, so the scanner does not trip on the script that contains it.
  Prove it: a gate run on a clean tree must report 0 hits *including the gate
  script itself*.
- Corollary for the docs themselves: never write the literal marker in prose
  (`BEGIN RSA PRIVATE KEY`, a full token prefix). The scan greps for that exact
  text, so the doc becomes a hit and the auditor's scanner trips on it too —
  name the pattern instead («private keys in PEM (RSA / OpenSSH)»).
- Report per class: found / not found / not revocable. "PAT: 0 matches" is a
  stronger statement than "risk accepted".
- Find the commits that introduced a leaked file (`git log --diff-filter=A --
  <path>`) — they define the window where the material was reachable.

## 3. Live-vs-history comparison by hash (never by value)

Purpose: decide *what actually leaked* and *which credentials are still usable*.
Rule: candidate values go through a pipe straight into a hasher — they are
never printed, never written to a report, never copied anywhere. Only hash
prefixes leave the machine.

```bash
PAT='(bot)?[0-9]{8,10}:AA[A-Za-z0-9_-]{30,}'      # adapt the pattern to the class; keep the optional `bot` prefix

# history side: hash every candidate value that appears in any revision
git grep -I -h -o -E "$PAT" $(git rev-list <ref>) -- 2>/dev/null \
  | sort -u | while IFS= read -r tok; do printf '%s' "$tok" | sha256sum | cut -c1-16; done \
  | sort -u > /tmp/hist-hashes.txt

# live side: same pipeline over the owner's own credential file(s),
# run locally on the owner's machine; only the hash list is kept
grep -ohE "$PAT" <credential-file> \
  | while IFS= read -r tok; do printf '%s' "$tok" | sha256sum | cut -c1-16; done \
  | sort -u > /tmp/live-hashes.txt

# overlap = credentials that are published in history AND still usable
comm -12 /tmp/hist-hashes.txt /tmp/live-hashes.txt
```

- Do not `tee` the intermediate output, do not enable shell tracing, do not paste
  the raw value into a chat or a document — the whole point of the hash is that
  the comparison is provable without moving the plaintext.
- To test whether a leaked value belongs to the *live identity*, hash the live
  service's own identity field the same way and compare prefixes. Never open a
  store in an editor to "check" it.
- Overlap non-empty ⇒ those credentials are still live and were published in
  history ⇒ the owner must decide on revocation. Present it as a decision list
  (hash prefix + origin file/commit), never as values, and never as an action
  taken silently.
- Overlap empty ⇒ the leaked material was test-only ⇒ scope the fix to the
  tree, the CI gate and the distribution form (no rotation needed).
- **Division of labour on a confirmed leak (owner's standing instruction):**
  report WHICH credential IDs the owner must revoke in the provider console
  (BotFather `/revoke` for bot tokens — IDs only, never values, never
  "the token is …"), and handle the repository side ourselves: history rewrite
  (`git filter-repo`/BFG over the value-shaped patterns), force-push with
  lease, CI gate against recurrence. Revocation in the provider console is the
  owner's manual step; do not wait for it before starting the repo-side
  cleanup, and do not mark the finding closed until BOTH sides are done.

## 4. Squash artifact (distribution form)

```bash
rm -rf /tmp/<proj>-auditor-squash && mkdir -p /tmp/<proj>-auditor-squash
git archive <ref> | tar -x -C /tmp/<proj>-auditor-squash
cd /tmp/<proj>-auditor-squash
git init -q -b auditor-squash && git add -A
git -c user.name=auditor -c user.email=auditor@local commit -q -m "squash for external audit"
tar -czf /tmp/<proj>-audit-squash.tar.gz --exclude=.git .
```

Verify the artifact itself:

```bash
rm -rf /tmp/check && mkdir -p /tmp/check && tar -xzf /tmp/<proj>-audit-squash.tar.gz -C /tmp/check
grep -rIlE 'ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|BEGIN RSA PRIVATE KEY|[0-9]{8,10}:AA[A-Za-z0-9_-]{30,}' /tmp/check || echo '0 hits'
find /tmp/check -name '*.redb' -o -type f -size +1M | head
```

Expected: 1 commit, 0 secret hits, 0 store files. Then build and test the
unpacked copy (`cargo test --lib` inside it) — a clean file list proves
hygiene, not that the snapshot compiles — and record the tarball's
`sha256sum` in the brief and the delivery message. Rebuild after every push
that changes the audited tree.

### Distribution hygiene: what must not ship

A clean secret scan does not mean a clean package. Inventory the artifact's
FILE LIST, not only its grep hits:

```bash
# what is actually in the package
find /tmp/check -type f | sed 's#/tmp/check/##' | sort
```

Owner-only material that is often tracked in the repo and must not reach an
external party: personal correspondence (letters, chat exports, notes to
agents), IDE/tooling state dirs, archive dumps of the working tree, backups of
the store.

Two ways to exclude it, prefer the first:

1. **`.gitattributes` `export-ignore`** — the file stays in the repository and
   in history, but `git archive` (and therefore the squash artifact) omits it:

   ```gitattributes
   # personal correspondence — never part of a distribution
   Переписка*.MD export-ignore
   PISMO_*.md export-ignore
   .aistudio/ export-ignore
   *.zip export-ignore
   ```

   For a whole directory use `dir/**`, not `dir/` — a trailing-slash pattern
   leaves the files inside at `unspecified`. Verify per FILE inside the
   directory: `git check-attr export-ignore -- <dir>/<file>` → `export-ignore: set`,
   and the path is absent from the unpacked artifact.

2. **Untrack the file** (`git rm --cached`) when it should not be in the repo
   at all — use only when the owner agrees; it changes what collaborators see.

After excluding, rebuild the artifact and re-run both the secret scan and the
file-list check. A stale artifact is an unaudited artifact.

## 5. Tree-hygiene CI gate

`scripts/check-tree-hygiene.sh` — the gate must scan **tracked** files:

```bash
while IFS= read -r -d '' f; do
  [ -f "$f" ] || continue
  # magic-byte check + size check + side-effect filename check
done < <(git ls-files -z)
```

Rules:
- `git ls-files -z`, not `find .` — build dirs (`dist/`, `target/`, `app/build/`)
  make a filesystem scan fail on itself.
- Size limit applies outside `assets/` and `public/` (images live there).
- Keep the known side-effect filenames as an explicit list — they are the
  fingerprint of the dispatcher bug that caused the leak.
- Wire it into CI next to the other gates, and run it locally before every push
  that touches the CLI or the data paths.

## 6. History rewrite after a confirmed leak (multi-remote repo)

When history itself holds the secret, the fix is a rewrite, not a revocation note. Procedure:

1. **Work in a throwaway mirror clone**, never in the working repo: `git clone --mirror <origin-url> /tmp/<proj>-rewrite && cd /tmp/<proj>-rewrite`
2. **Replace by value, not by pattern name:** `git filter-repo --replace-text <file>` where the file lists each leaked value on its own line with `==> [REDACTED]`. Value-shaped replacement cannot miss the `bot<id>:`-prefixed form of a token the way a prefix regex can, and it rewrites every encoding of the same value at once.
3. **Push the rewrite to EVERY remote** with `--mirror` — a plain force-push of one branch leaves every other remote serving the old history: `git push --mirror <remote>` for each entry of `git remote -v`.
4. **Purge the local clone:** `git fetch --force <remote>` per remote, then `git reflog expire --expire=now --all` and `git gc --prune=now --aggressive`. Old objects stay reachable through reflogs until this step, so without it the "clean" clone still contains them.
5. **Re-scan to prove 0 matches** over all revisions (`git grep -E <pattern> $(git rev-list --all)`) AND over the raw object store (`git cat-file --batch-all-objects`), because reachability and presence are different claims — reflog expiry removes the first, only the object-store scan proves the second.
6. **Record the rewrite in the DEP doc** (what was removed, that every remote was force-pushed, the 0-match scan result) and leave provider-side revocation (e.g. BotFather `/revoke`) as an explicit owner decision item — never mark the finding closed on the repo side alone.

*Why:* a rewrite pushed to only one remote stays cloneable from the others, and a local clone without reflog-expiry + gc still holds the leaked objects even after a force-push — both halves are required for "history is clean" to be a verified claim, not an intention.
