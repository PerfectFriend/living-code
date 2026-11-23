---
name: external-audit-handoff
description: "Use when handing a project to external auditors."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [audit, handoff, secrets, distribution, briefing, external-review]
---

# External audit handoff

**Trigger**: "write a letter to the auditors", "send the project for audit", "prepare an audit package", "the auditor sent a prioritized map — work through it", "can I invite the auditor?", "make a squash copy for them".

**Outcome**: the auditor receives code that cannot leak the owner's secrets, a brief they can verify themselves, and a work order with an explicit "do not re-check this" list.

## When to Use

Use when the OWNER's project is going to an external reviewer (security audit,
third-party code review, paid audit round, freeze review) — before the
invitation goes out, and again whenever the auditor returns a prioritized map.
Not for the opposite direction: auditing someone else's repo is `code-audit`.

## Procedure

1. **Sweep the tree before promising anything** — recipe in `references/secret-sweep.md`.
   - Scan tracked files by **magic bytes**, not only by text grep: key-value stores (redb/leveldb/sqlite) keep key material in cleartext inside a binary container, so a text scan reports "clean" while the file leaks the mnemonic.
   - Treat any file whose *name* was produced by a program as suspect: a data file named after a CLI command (`doctor`, `light`, `--help`) is a dispatcher bug, not a user file.
2. **Determine what actually leaked before rotating anything** — compare by hash, never by content:
   - Hash each candidate secret you find in the repository, hash the matching entries of the owner's own credential stores, and intersect the two hash sets. Hashes only — the plaintext never leaves the machine, is never printed, and is never written into a report.
   - The answer sets the scope: a leaked *test* identity needs no rotation of the live node; a leaked *live* credential does.
   - Live-vs-history comparison converts "historical secrets, risk accepted" into "these N credentials are still usable" — that list is what the owner must decide on.
3. **Choose the distribution form before writing the letter**:
   - If the history holds credentials, full `git clone` is not an option → ship a squash artifact (one commit).
   - Build it with `git archive <ref> | tar -x -C squash` + fresh `git init` + one commit.
   - Verify **the artifact**, not the source tree: unpack the tarball to a temp dir and re-run the strict scan and the size/magic checks on the unpacked copy.
   - The artifact must contain **no owner-only material**, not merely no secrets: personal correspondence, IDE/tooling dirs and archives tracked in the repo ship to the auditor unless excluded. Mark them `export-ignore` in `.gitattributes` (they stay in the repo, absent from `git archive`), then verify the unpacked artifact's FILE LIST, not only its secret hits.
4. **Bind the brief to one exact commit** — the audited base plus a "what changed since the previously promised base" block carrying real `git log --oneline <prev>..<head>` and `git diff --stat <prev>..<head>` output. Auditors working "diff-only" need the diff inline. Keep that "what changed" list as a living readiness note inside the repo (e.g. a `docs/releases/` entry updated on every finished phase) and quote it in the brief — a diff block reconstructed from memory at handoff time is stale by definition.
5. **Write the brief** — skeleton in `templates/auditor-brief.md`: verified metrics with the commands that produce them, closed findings, prioritized work (P0…Pn) with the reason for the priority, an explicit "no re-audit needed" list, and an honest "not done / not verified" section.
6. **Land a gate so the leak cannot return** — a CI gate failing on secret containers, oversized non-asset files and known side-effect filenames (see `references/secret-sweep.md`). The gate scans **tracked** files (`git ls-files`), not the filesystem: build dirs make a filesystem scan fail on itself.
7. **Deliver**: the brief lives in the repo (`docs/audits/…`), is committed, and goes out as an attachment of that same file — never a second, divergent copy.

## Working an auditor's prioritized map (the work order)

- The auditor's order **is** the work order; do not silently re-rank it. One item = one commit, each with its own proof (tests green before and after).
- Test-first: write the failing test, watch it fail for the stated reason, then fix. A test that already passes before the fix proves nothing.
- Fix the class, not the instance: a finding is usually a symptom of a missing invariant (a command list that drifted from the dispatcher). State the invariant in the commit message.
- Anything needing an owner decision (rotate? rewrite history? change the threat model?) becomes an explicit question — not silently decided, not silently deferred.
- The live service must survive the work: after a change to dispatch, paths, units or the daemon binary, re-check daemon/monitor/API liveness and restart whatever the test run killed.

## Verifying a returned audit report against a moved HEAD

An audit is a snapshot of one ref; by the time it is worked, HEAD has moved. Before fixing anything:

1. **Re-verify EVERY finding against current HEAD** — grep the cited symbol, read the cited lines, classify each item fixed / partially / open with the evidence (file:line). Only open items enter the work order. An audit written against ref X says nothing about HEAD Y; a large share of a stale "open" list may already be closed.
2. **Prove closure by RUNNING the named regression test** (`cargo test -p <crate> <test_name>`), not by reading the fix. Prefer a test that asserts the invariant itself (e.g. "the vault file must not contain the encryption key") over a test of the symptom — that test is the durable closure proof.
3. **Commit the verification** as a status doc in `docs/audits/` — per-finding table (status + evidence + command that produced the verdict) — so the next audit round diffs against it instead of re-deriving it.
4. **Audit docs and tree as two independent claim sets.** Investor-facing docs must label not-yet-implemented crypto as simulation/roadmap and must never claim "audit closed" or "leadership" for undeployed/unaudited components; fix those overclaims in the same pass as the code findings.

Pitfalls for this phase:

- **"Open in the report" ≠ "open in HEAD."** Diff the finding against current code first; fixing an already-fixed item wastes a commit and confuses the audit trail.
- **`git add -A <dir>` sweeps in unrelated uncommitted work** (a prior session's fixes sitting in the working tree land in your commit). Inspect `git show --stat HEAD` before pushing; commit leftovers deliberately or unstage them — never push them by accident.
- **Verify the push, don't trust the exit code:** `git ls-remote origin refs/heads/main` must equal local `git rev-parse HEAD` before calling the branch LIVE.

## Pitfalls

- **Text grep is not a secret sweep.** Binary key-value stores keep `identity_mnemonic` in cleartext; only a magic-byte check finds them.
- **Removing the file does not remove it from history.** The material stays reachable at the commits that added it → distribution must be squash-only until the owner decides about rewriting history.
- **"Not revoked" is not the same as "not usable".** Compare live credentials with history by hash; report the overlap as a decision list (which credential IDs, which files/commits), never values.
- **Never print a secret to prove it leaked.** Hash-compare and report hash prefix + origin path/commit.
- **A secret sweep is a literal grep — prose that spells out the prefix trips it.** A doc that writes the full marker (`BEGIN … PRIVATE KEY`, a token prefix) is a scan hit even though no key exists there, and the auditor's own scanner flags it too. Describe the pattern by NAME in docs, and make the scan pattern value-shaped (require the material, not the prefix).
- **The artifact must contain no owner-only material, not just no secrets** — see step 3; a "0 secret hits" artifact that still carries the owner's private correspondence has not been cleaned.
- **A CI gate that scans the filesystem fails on build artifacts.** Scan tracked files; exempt the asset and public directories from size limits.
- **A brief saying "risk accepted" without naming the decision owner is not a decision.** Write who must decide what, by when.
- **Do not instruct the auditor to `git clone` a repo whose history holds credentials** — that instruction silently hands over the keys.
- **Rebuild the squash artifact after every push that changes the audited tree**, and re-scan it; a stale artifact is an unaudited artifact.

## References

- `references/secret-sweep.md` — sweep, live-vs-history hash comparison, squash build + verification, tree-hygiene CI gate.
- `templates/auditor-brief.md` — auditor brief skeleton.
