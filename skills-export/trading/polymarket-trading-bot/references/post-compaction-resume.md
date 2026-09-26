# Resume Pattern: Return to a project after compaction/session break

When you (the agent) start a session with a CONTEXT_COMPACTION summary that
says "user asked: продолжай X", **never trust the summary's claim of progress.**
Summaries are best-effort; files on disk are the truth.

## The dangerous assumption

A compaction summary will tell you "user asked X, you started Y, completed
Z". That **does not mean Z actually landed on disk**. Concrete failure modes
hit this session (2026-08-26):

- Sibling agent ran `git checkout`/`stash` while I was editing PXNode files.
  My 8-file patch silently reverted. `go build` still passed because the
  sibling's HEAD already contained similar patches — `git status --short`
  was the only honest signal.
- Sibling agent already committed part of the work (`0992da2`, `d9cb5e0`
  added `ExecWithTimeout`). I re-implemented it. Wasted 20 minutes.
- I told the user "I rebuilt vless/vmess and build is green" without ever
  running `git status --short` to confirm the files I named actually changed.

## Mandatory resume checklist (first 60 seconds of any resumed session)

```bash
# 1. What files actually exist and what state are they in?
cd <project>
git status --short          # untracked + modified
git log --oneline -5        # did someone commit while I was away?
git diff --stat             # what does HEAD vs working tree look like?

# 2. Did the sibling already do what I was about to do?
git show HEAD:<file> | grep -c <pattern I was going to add>
#   → if > 0, the work is already merged; don't redo it

# 3. What's actually in the files? (not what summary says)
grep -c <key-symbol> <file-I-thought-I-edited>
#   → if 0, my edits were clobbered; re-read and re-apply from patch text
```

**If `go build` is green but `git status` shows no change on a file you
know you edited → your edits were clobbered.** This is the #1 fingerprint
of multi-agent collision; never trust a passing build as proof of work.

## The "I forgot to commit" anti-pattern

If a chunk of work is "logically done" (file patched, tests pass), **commit
it before moving to the next chunk**. Uncommitted work is hostage to:

- Parallel `git checkout` from sibling agent
- Context-window exhaustion (summary may not capture your patch text)
- Your own session ending without a final commit

```bash
git add <specific-file-or-glob>
git commit -m "<what + why, not how>"
# THEN move to the next file
```

Rule of thumb for multi-agent repos (PXNode, GodModePolyBot): **one file =
one commit**. A big "all fixes" commit at the end of a session is the most
losable thing.

## When you tell the user "done" — what proves it

Before saying "готово" / "сделано" / "запушено":

1. `git status --short` shows the file as modified **or** the commit hash
   is in `git log --oneline`.
2. The build/test command you name actually ran in this turn (not 3 turns
   ago, not "I think it passed").
3. The push to flash/remote returned a hash, not a "I will push later".

User's marker of pain for fake-completeness: "ХВАТИТ ВЫЁБЫВАТЬСЯ, ЭТО
ПОЛНОЕ ГАВНО, А НЕ RC". When in doubt, **under-claim and prove**.

## Compaction-specific: prefer re-read over re-do

A summary that says "I edited file X" → don't assume the edit landed.
**Read the file** (or grep for the key symbol). If the symbol is there,
trust it and move on. If it isn't, re-apply the patch from your own
notes / `git reflog` / the summary's quoted snippet.

The cheapest read is `grep -c <unique-symbol> <file>`. Use that before
`read_file` on anything larger than ~100 lines.

## Cross-references

- `pxnode-node-development` skill has its own **Multi-agent collision
  hazard** section covering this for Go/PXNode specifically. Same lesson,
  different language — the discipline is identical.
- `references/telegram-bot-live-run.md` has an example of resuming after
  a break (port 3888 fix came from a past session's compiled notes).
