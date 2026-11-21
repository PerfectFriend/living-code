---
name: codebase-audit
description: Use when auditing a codebase and reporting findings.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [audit, codebase, tauri, desktop]
    related_skills: []
---

## When to Use

Use this skill when you need to audit a software project's codebase and produce a verified findings report covering structure, tech stack, build state, tests, security posture, and gaps. It applies to any project with source files, build scripts, and configuration — not just Tauri apps.

## Always-on rules

- Start from intent files: README.md, install scripts, THIRD_PARTY_NOTICES.md, and config/*.json before touching source. They tell you what the project claims to be.
- Check both app/src/ and app/dist/ for frontend assets. Tauri apps often build to dist/ and ship nothing under src/. Never conclude a file is missing until both locations are checked.
- Verify build state against install.log and the actual target directory, not against what scripts claim. Paths in launch scripts may diverge from CARGO_TARGET_DIR used during build.
- Check git status but handle a missing .git directory gracefully — it is not an error condition.
- Mark every finding as verified (from logs, test output, or running binaries) or claimed (from docs only). Do not present claimed behavior as verified.
- When the audited project is mid-development, classify every gap as **broken** (regression), **dead** (written but not wired in), or **unbuilt** (planned, not implemented) — never report an unbuilt item as a defect.
- **When a new revision of an audit corrects an earlier revision's claim, edit the claim in place and mark the revision in the header** — do not leave the old, now-wrong statement in the body for a reader to trip over.
  *Why:* an audit is a snapshot of verified facts; a stale finding left in place reads as a live defect and silently misleads the next reader (and inflates the severity count).
- **When a re-audit changes the headline, say explicitly whether the code regressed or the method widened** — "the headline moved from 94% to 80% because three modules that were never scored are now scored, not because anything broke" is a finding the reader needs; a bare percentage change reads as a regression.
  *Why:* a widened method legitimately lowers a score, and an unexplained drop makes the earlier audit look wrong rather than narrower.
- **Derive the headline from the component table, never assert it independently.** Report the LOC-weighted mean of the code components and the unweighted mean across all components, and explain the gap between them.
  *Why:* the two means answer different questions — the LOC-weighted one tracks where the code is, the unweighted one tracks what a user reaches for first, and the components that are both small and unready are exactly what a LOC-weighted average hides.
- **An audit that a plan will be built from must have its lowest-scoring rows re-verified against the source before the plan is written.** A plan multiplies the audit's errors into tasks, so a wrong low score becomes a wave of work against a component that was already finished. Re-read the source for the three lowest rows and confirm each verdict before freezing the plan.
  *Why:* a plan inherits its input's mistakes at a multiplier — an audit row scored on the wrong criterion produces tasks whose only outcome is to implement something that already worked.
- **A "zero occurrences in library code" claim needs a mechanical boundary, not an assertion.** Split the count at the boundary (e.g. the `#[cfg(test)]` line) and report what remains, rather than quoting a whole-file grep as if the whole file were library code.
  *Why:* a whole-file count contradicts a "library code has none" claim, and the contradiction only surfaces when a reader greps the file themselves.
- Verify every fix twice before claiming it: an automated test that failed first and passes after (RED→GREEN), plus a live re-probe of the running artifact.
- Distinguish real features from simulations: look for [SIM]/[live] tags, placeholder stubs, and SIM-marked UI. Report them separately.
- Never include credentials, keys, or secrets in the report. Redact anything found with [REDACTED].

## Procedure

1. Read top-level project files: README.md, THIRD_PARTY_NOTICES.md, install.sh / install.ps1 / install.bat, launch.sh / launch.bat.
2. Read app configuration: package.json, Cargo.toml, tauri.conf.json, rust-toolchain.toml, w420.config.json.
3. Read backend source: all modules under src-tauri/src/ (lib.rs, main.rs, bridge.rs, tor.rs, sysops.rs, updates.rs, harden.rs, etc.).
4. Read frontend source: check app/src/ first, then app/dist/ for index.html and .js modules. Read scripts referenced from index.html.
5. Read tooling: tools/fetch-sidecars.mjs, tools/sidecars.lock.json, tools/grant-tun.sh, tools/tests/*
6. Check build artifacts: git status (if repo exists), src-tauri/target/ or CARGO_TARGET_DIR, install.log for build/test outcomes.
7. Verify claimed test results against install.log and any test fixtures under tests/fixtures/.
8. Live-smoke any restored or running service: start the binary on a COPY of its data directory with non-default ports (env-overridden listen/API addrs), probe its API end to end, then stop it by exact process name (`pgrep -x <binary>`; never `pkill -f` a pattern that can match your own shell).
9. Compile the audit report: project identity, tech stack, verified state, unverified claims, problems found, verdict.

## Pitfalls

- Tauri frontend may be in app/dist/ not app/src/ — check both before concluding files are missing. Assuming src is the source fails on built projects where dist/ is the shipped frontend.
- install.sh launch paths may reference app/src-tauri/target/release/ while the build used a different CARGO_TARGET_DIR — verify the target path matches what launch.sh/launch.bat actually exec, or the shipped shortcut will point at nothing.
- read_file truncates large files at ~120 lines; use offset and limit to page through the rest rather than assuming you saw the whole file.
- ls -la may exit non-zero on some paths; use targeted directory listings instead of broad recursive listings.
- A missing .git directory makes git commands fail — handle gracefully with 2>/dev/null and continue; do not treat absence of git as a project defect.
- A JSON-RPC-over-WebSocket API that closes the connection after one reply needs ONE CONNECTION PER CALL in probes — a shared connection times out after the first response because the server sends Close and breaks its loop.
- When patching files whose old_string comes from a compacted conversation, re-read the exact region first — text reconstructed from memory does not match; the matcher needs the real current bytes.
- Foreground terminal commands reject `&` backgrounding — start daemons with background=true and health-check them in a separate call.
- Install scripts may run full system updates (e.g. pacman -Syu on Arch) — note as an operational consideration, not a bug.
- **Release-readiness audits score each layer as a percentage** (wire/core %, per-protocol %, packaging %), sum to one headline figure, and pair every gate with a pass/partial/fail marker plus the exact command that proves it. Classify each remaining gap as broken / dead / unbuilt so an unbuilt item is never presented as a defect, and state explicitly that no unbuilt item is reported as a defect and no defect is reported as unbuilt.
  *Why:* a single pass/fail verdict hides which layer is the blocker; per-layer percentages plus a gate table make the remaining work an ordered list instead of a wall of findings, and the broken/dead/unbuilt split keeps the severity count honest.
- **A module reachable only from a diagnostic/probe binary is "dead" for library users, even when the probe proves the protocol works.** Count it as unbuilt until a public API exists, and reclassify it to a working layer only after the probe was rewritten to drive that public API and a live run passed through it.
  *Why:* a hand-rolled probe proves the probe's bytes, not the shipped API — a library user calling the same protocol through the public path may hit a completely different code path.
- **Run a reachability census over the whole repo, not just the crate's entry point, to find dead public modules.** For each `pub` module or type, count references outside its own file: `grep -rn "Symbol" --include='*.rs' . | grep -v 'own_file.rs'`. A symbol that appears only in its own definition and its own inline test is dead code that a library user can call and get an unexercised path.
  *Why:* a module with a green inline self-test reads as working in every per-file check; only a repo-wide reference count reveals that nothing ever reaches it.
- **A public module that only wraps a synchronous implementation in `spawn_blocking` is not an async implementation — score it on what it claims.** Name the mismatch in the audit row; it is the difference between a facade and a feature.
  *Why:* "async" in the name is a promise about the calling model, and a thread-offload satisfies the type signature while violating it.
- **Per-feature-config test counts measured in one shared build directory can be phantom-different.** Measure each config in its own clean target directory before reporting per-config counts.
  *Why:* a stale build artifact from a previous config gets linked into the next one, producing a spread of counts that looks like a real per-config difference and is pure artifact — the same fingerprint-staleness trap that also breaks integration-test imports.
- **When a revision changes published percentages, correct the summary table and the detailed table together.** Fix the old number in place and list the old→new pairs explicitly, so the document never holds two conflicting values for the same component.
  *Why:* a detailed table with corrected numbers under a summary table with the old ones is a contradiction a reader resolves by trusting the wrong one.
- **Validate a generated markdown table by counting UNESCAPED pipes.** A cell holding a shell operator (`|| true`) or a regex breaks the table unless the pipes are escaped (`\|\|`), and a naive `line.count('|')` then flags the *escaped* row as inconsistent while missing the row that actually breaks. Count with `re.findall(r'(?<!\\)\|', line)`, and reword shell operators out of table cells instead of escaping them.
  *Why:* the table is the deliverable — a row that renders as extra columns splits one component's evidence across two, and the checker reports the escaped row rather than the broken one.
- **After a large scripted markdown edit, verify the document's structure before continuing.** A replacement string carrying escape sequences or nested heredoc markers can write a file whose tail is silently cut while the edit reports success. Check that every section header is still present, that code fences are balanced (the count must be even), and that the last known-good line is still the last line. If the tail is lost, restore it with `git show HEAD:<path>` and re-apply the addition by writing the block to a separate script file rather than embedding it in an inline heredoc.
  *Why:* the truncated document still renders and still looks plausible in a diff — the loss surfaces later, when a reader follows a section that no longer exists, or when the next edit's anchor fails to match.

## references/

- `references/tauri-app-structure.md` — Tauri v2 project layout: what to check in each layer (Rust backend, frontend, configs, binaries, tests).
- `references/release-readiness-audit.md` — report shape for a release-readiness audit: headline %, per-layer table, verified-state block with the commands, live-interop table, broken/dead/unbuilt classification, gate table, and how to revise an audit that corrected an earlier claim.