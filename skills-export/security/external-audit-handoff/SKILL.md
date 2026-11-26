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
   - If the sweep over ALL history is clean AND the repo is already public, `git clone` at the pinned commit is acceptable — still ship the squash artifact with its sha256 as the canonical hash-stamped snapshot.
   - Build it with `git archive <ref> | tar -x -C squash` + fresh `git init` + one commit.
   - Verify **the artifact**, not the source tree: unpack the tarball to a temp dir, re-run the strict scan and the size/magic checks on the unpacked copy, and build+test the unpacked copy — a clean file list does not prove the snapshot compiles.
   - The artifact must contain **no owner-only material**, not merely no secrets: personal correspondence, IDE/tooling dirs and archives tracked in the repo ship to the auditor unless excluded. Mark them `export-ignore` in `.gitattributes` (they stay in the repo, absent from `git archive`), then verify the unpacked artifact's FILE LIST, not only its secret hits.
4. **Bind the brief to one exact commit** — the audited base plus a "what changed since the previously promised base" block carrying real `git log --oneline <prev>..<head>` and `git diff --stat <prev>..<head>` output. Auditors working "diff-only" need the diff inline. Keep that "what changed" list as a living readiness note inside the repo (e.g. a `docs/releases/` entry updated on every finished phase) and quote it in the brief — a diff block reconstructed from memory at handoff time is stale by definition. If the repo has a launch prompt (`docs/AUDIT-PROMPT.md`), refresh it at handoff time too: rebind the HEAD it names and re-check its zone file lists, expected test counts and env paths — all of them drift, and a stale prompt sends auditors to dead files and wrong expected numbers.
5. **Write the brief** — skeleton in `templates/auditor-brief.md`: verified metrics with the commands that produce them, closed findings, prioritized work (P0…Pn) with the reason for the priority, an explicit "no re-audit needed" list, and an honest "not done / not verified" section.
6. **Land a gate so the leak cannot return** — a CI gate failing on secret containers, oversized non-asset files and known side-effect filenames (see `references/secret-sweep.md`). The gate scans **tracked** files (`git ls-files`), not the filesystem: build dirs make a filesystem scan fail on itself.
7. **Deliver**: the brief lives in the repo (`docs/audits/…`), is committed, and goes out as an attachment of that same file — never a second, divergent copy.

## Working an auditor's prioritized map (the work order)

- The auditor's order **is** the work order; do not silently re-rank it. One item = one commit, each with its own proof (tests green before and after).
- **Gate every push the same way**: `cargo test -p <crate> --features <flags the finding touches>` must show 0 FAILED, `cargo clippy -p <crate> --all-targets -- -D warnings` must show 0 errors, then commit + push and confirm LIVE (`git ls-remote origin refs/heads/main` == `git rev-parse HEAD`). Long builds (>2 min) run as background processes with notify — write logs to /tmp, poll them in a later call, never block the turn on a foreground cargo run.
- Test-first: write the failing test, watch it fail for the stated reason, then fix.
- **Reproduce the defect before fixing it, against the PRE-FIX code.** For a finding on code you did not write, the proof is a run where the new test fails with the fix stashed (`git stash push -- <file>` → run the test → expect failure → `git stash pop`). A test that only compiles against the NEW API cannot serve as that proof — write it against the old surface, or state plainly in the response that the defect was confirmed by reading the old code path (file:line) instead of by execution. Never report a defect as "reproduced" when it was only read.
- **Confirm the auditor's mechanism, not only their location.** The reporter's causal chain can be wrong while the defect is real (and sometimes the real defect is worse than reported). Describe what the code actually does, with the file:line that proves it.
- **Classify every finding into exactly one bucket** — already fixed since the audited ref / confirmed and fixed / confirmed and accepted with the named owner decision and target release / not a defect (design choice) — and put the table in the response doc. Never drop a finding silently; "we did not agree" is a bucket, not a deletion.
- Fix the class, not the instance: a finding is usually a symptom of a missing invariant (a command list that drifted from the dispatcher). State the invariant in the commit message.
- **Ship a flagged protocol mixed-mode, not as a hard switch:** put the feature in `default` features, bind the new listener to its own port behind an env var where `0` disables it (`NEXXUS_P2P_V4_PORT=0`), and keep the old listener running — peers on the old wire version keep working while the new one is exercised. Same-port auto-upgrade is fine once the new handshake carries a magic prefix the old framing can never produce (see `references/rust-fix-loop.md`, "sniff a magic prefix"): sniff those bytes in the accept path and dispatch, with the peek wrapped in the handshake timeout. What belongs to a later major release is a bare hard switch that kills the old port.
- Anything needing an owner decision (rotate? rewrite history? change the threat model?) becomes an explicit question — not silently decided, not silently deferred.
- The live service must survive the work: after a change to dispatch, paths, units or the daemon binary, re-check daemon/monitor/API liveness and restart whatever the test run killed.

### Sweep classes worth grepping the whole tree for when an audit lands

- **Silent-fallback error mapping.** A crypto helper that turns an internal failure into zero bytes or an all-zero key (`.unwrap_or_else(|_| vec![0u8; n])`, `.unwrap_or([0u8; 32])`) produces an artifact that looks valid and can never be decrypted. Make the helper return `Result` and update every call site — census the call sites first (`grep -rn '<fn>(' src/ tests/`), then change the signature and let the compiler enumerate the work.
- **Fail-closed persistence.** A loader that maps "file exists but cannot be decrypted/parsed" to "no file" lets the next write destroy the real state. Return three states (absent / loaded / error) and refuse to start on the error state; a test must assert the file is byte-identical after the refused start.
- **State machines that mutate before authenticating.** Decrypt/verify paths must work on a staged copy and commit only after the tag verifies, otherwise one forged frame permanently desynchronises the peer. The same rule applies to the encrypt side: do not advance counters/chain keys before the ciphertext is actually produced.
- **Discarded error replies.** A client that ignores a rejection response reports success while the payload is gone. Check the reply type and surface the failure.
- **Partially consumed multi-item frames.** A response frame may carry several items; acknowledging (removing) all of them while returning only the first destroys the rest. Buffer the remainder and hand it out one by one.

### The response document

- One table: finding ID → status → evidence (file:line or test name) → commit.
- Current metrics with the command that produced each number (test counts per config, lint, audit) — a number without its command is not evidence.
- An honest corrections section: where the report is wrong about the current tree (a module it says is missing exists; a metric differs because of feature configs or a stale snapshot). State the fact; do not argue.
- A closing re-audit request naming the closed critical items and pointing at the regression tests, so the auditor can check their own acceptance criteria rather than only the diff.
- Keep the document in the repo (`docs/…`) and send that exact file — never a second, divergent copy.

## Verifying a returned audit report against a moved HEAD

An audit is a snapshot of one ref; by the time it is worked, HEAD has moved. Before fixing anything:

1. **Re-verify EVERY finding against current HEAD** — grep the cited symbol, read the cited lines, classify each item fixed / partially / open with the evidence (file:line). Only open items enter the work order. An audit written against ref X says nothing about HEAD Y; a large share of a stale "open" list may already be closed.
2. **Prove closure by RUNNING the named regression test** (`cargo test -p <crate> <test_name>`), not by reading the fix. Prefer a test that asserts the invariant itself (e.g. "the vault file must not contain the encryption key") over a test of the symptom — that test is the durable closure proof.
3. **Commit the verification** as a status doc in `docs/audits/` — per-finding table (status + evidence + command that produced the verdict) — so the next audit round diffs against it instead of re-deriving it.
4. **Audit docs and tree as two independent claim sets.** Investor-facing docs must label not-yet-implemented crypto as simulation/roadmap and must never claim "audit closed" or "leadership" for undeployed/unaudited components; fix those overclaims in the same pass as the code findings.

Pitfalls for this phase:

- **"Open in the report" ≠ "open in HEAD."** Diff the finding against current code first; fixing an already-fixed item wastes a commit and confuses the audit trail.
- **Verify a returned audit against the WORKING TREE, not only HEAD commits.** A finding can be already fixed but uncommitted — run `git status --short` before classifying; commit verified fixes deliberately by path, do not let a later `git add -A <dir>` sweep them in unreviewed.
- **`git add -A <dir>` sweeps in unrelated uncommitted work** (a prior session's fixes sitting in the working tree land in your commit). Inspect `git show --stat HEAD` before pushing; commit leftovers deliberately or unstage them — never push them by accident.
- **Verify the push, don't trust the exit code:** `git ls-remote origin refs/heads/main` must equal local `git rev-parse HEAD` before calling the branch LIVE. When several background jobs run the same commit/push, the losers exit non-zero on "nothing to commit" — that is a race, not a failure; judge by the ref comparison, not per-job exit codes.

### Several external reports land at once (multi-model round)

When N critic models return reports together (as files), consolidate BEFORE fixing anything:

1. **Build ONE unified table, not N lists.** Map each report's finding IDs onto unified IDs — dedup the same defect several reports found (same file:line, same mechanism). When reports disagree on severity, the parent arbitrates and records the arbitration in the table.
2. **Parent re-verifies EVERY unified finding on current HEAD** — grep the cited symbol, read the cited file:line. A report is a claim about its snapshot ref, not about HEAD; only parent-verified-open items enter the work order. An environment disclaimer inside a report ("nothing was compiled in this environment") is NOT a finding — re-run the commands yourself and record the real numbers as evidence.
3. **Commit the arbitration and the plan into the repo BEFORE executing**: a response doc (unified ID ↔ report IDs ↔ severity ↔ verified file:line ↔ status ↔ sprint) and an evolution-plan doc (sprints in execution order, owner-decision items separated from code fixes). Push both live-verified (`git ls-remote origin refs/heads/main` == `git rev-parse HEAD`) so the audit trail shows the plan before the fixes land.
4. Then execute exactly like a single-report work order: one commit per item, regression test RED on pre-fix code first, full suite + `clippy -D warnings` green, push live-verified per item.
5. **On a wrong fix, rework the item — do not stack a corrective patch on the fix.** Owner's rule: if a fix turns out wrong, redo the whole item from its failing test, not a point edit on top.

### Supply-chain rules for the audit round

- **Sign the release artifacts the auditor will run.** minisign pattern: CI writes `SHA256SUMS` over all assets + `SHA256SUMS.minisig` (private key in a repo secret, base64; public key committed at `keys/<name>.pub`), both attached to the GitHub Release; a `scripts/verify-release.sh <tag>` re-verifies a download. Gate the release job on the signature step — an unsigned release must not publish. Keep the private key only in the local secrets store; set the repo secret with `gh secret set` reading from that local file, never paste the key into chat or docs.
- **`curl | bash` installers must pin a release and verify it, never clone `main`.** Add `--version=<tag>`: checkout `tags/<version>`, prefer the signed prebuilt binary from the release (verify minisign signature + the `sha256sum -c` entry) over building from a moving branch; fall back to a source build only when the release has no assets.
- **Docs are a second claim set: fix overclaims in the same pass as code.** Investor/marketing docs must not claim "audit closed", "leadership", or present simulation/roadmap crypto (PQ, SNARK PoR) as implemented; label them simulation/Phase N. Contracts without an on-chain deployment are DRAFT, not "audited".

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

- `references/secret-sweep.md` — sweep, live-vs-history hash comparison, squash build + verification, tree-hygiene CI gate, and the multi-remote history-rewrite recipe after a confirmed leak (§6).
- `references/rust-fix-loop.md` — Rust fix-loop pitfalls: signature changes vs test call sites, verifying a new crate's API from the vendored registry source, pinning GitHub Actions by SHA via git ls-remote, hedged parallel I/O over borrowed refs, streaming large files.
- `templates/auditor-brief.md` — auditor brief skeleton.
