---
name: multi-zone-security-audit
description: "Audit repos via fresh-context subagent fan-out, then fix."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [audit, security, subagent-fanout, verification, code-review]
---

# Multi-Zone Independent Security Audit (no external paid models needed)

## When to Use

Trigger: "аудит проекта", "проведи сторонний аудит", "security review of this repo", "find vulnerabilities before release". Any repo where an independent multi-angle security/quality sweep is wanted and paid external models are not available or not needed.

Run the audit as a **fan-out of 3-4 subagents with fresh context** (delegate_task), each owning a disjoint zone of the repo. Same model is fine — independence comes from the clean context and the zone split, not from a different vendor. Proven on simplex-rs (3 zones, 30+ findings, all headline findings re-verified by the parent).

## Workflow

1. **Split zones** so no two children read the same files (e.g. crypto/wire-parsing · agent/session/ratchet · transport/TLS/FFI/secrets/docs). Give each child: repo path, exact build/test env exports, HEAD commit, its file list, a concrete hunt list, and this output contract:

   ```json
   {"findings": [{"severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO", "file": "...", "line": 0, "fragment": "<code>", "issue": "...", "fix": "..."}], "could_not_verify": "..."}
   ```

   Demand: **file:line + short code fragment for every finding**; a mandatory `could_not_verify` section; respond in the user's language; **report early, don't hold findings** (provider stalls kill long runs).

2. **Secrets sweep first, yourself**: `git log --all --diff-filter=A --name-only` + `git rev-list --all --objects` greps for `.env|.pem|id_rsa|token|secret|...` — report file NAMES/shapes only, never contents, use `[REDACTED]`. History deletion does not un-leak: note rotation requirement.

3. **On child failure** (provider stall/429): read its live transcript (`~/.hermes/cache/delegation/live/<deleg-id>/task-N.log`) — salvage whatever findings it already gathered — then re-dispatch that zone as a new fan-out unit. Never re-dispatch into the same window that just 429'd.

4. **Parent re-verifies headline findings** before reporting them upstream: grep the cited function, read the code at file:line. Mark each finding "parent-verified" or not. Subagent summaries are self-reports.

5. **Consolidate** into one severity-ranked table (dedup across zones), with a "could not verify" list. Present to the user before fixing when they asked to review first.

6. **Fix in stages**, priority order (CRITICAL → HIGH → MEDIUM → LOW), **one commit per finding/item**. Per item: write the regression test FIRST and watch it FAIL against the unfixed code (RED), then patch, then GREEN — a test that passed before the fix proves nothing. Regression tests for panic-on-wire-input fixes: feed malformed input, assert `Err`, not panic. Verify per item: `cargo test --workspace` + `cargo clippy --workspace --all-targets -- -D warnings` in BOTH default and feature configs, plus any separate-crate suites (desktop) and the e2e smoke step when the repo has one → commit → `git pull --rebase origin main && git push origin main` → **liveness check**: `git ls-remote origin <branch> | cut -f1` must equal `git rev-parse HEAD`; a push message alone is not proof the ref moved. Batch acceptance gates: `git grep <build-user>` over tracked code is empty (no machine-specific paths), no tracked non-asset file >1 MB, and `<daemon> doctor` in an empty dir creates no files.

7. **Document**: append a numbered block to `docs/AUDIT-REPORT.md` mapping every finding ID → CLOSED (commit) / ACCEPTED (reason) / OPEN, plus final metrics (tests N/N, clippy 0, live interop if applicable).

## Standing rules

- Never trust a length prefix before bounding it; never `unwrap/expect/index` on wire data in parse paths — return `Err`.
- Fail-closed on crypto negotiation (E2E ratchet missing ⇒ refuse to send plaintext).
- Panics on attacker-controlled input = remote DoS, severity HIGH+.
- Key-type confusion: validate full key templates and require the expected algorithm at every parse site.
- Tests green ≠ live system verified — report suite and live results separately.
- No credentials/tokens/keys in any report, skill, or summary — `[REDACTED]` only.
- Pin the toolchain for a reproducible audit: `rust-toolchain.toml` with an exact `channel = "X.Y.Z"`, never `stable` — CI must use the pinned channel too. CI should run the e2e smoke after a release build and point desktop/integration tests at the workspace-built binary via an env var (e.g. `CARGO_TARGET_DIR_NEXXUS`), never a hardcoded build-host path.
- Findings that need an OWNER DECISION (threat-model wording, key custody, "fix vs. accept"): do not code — write an ADR draft listing each variant with effort estimate and a recommendation; implement only after the owner picks. A code change to a frozen path is an explicit, separately-flagged PR, not a drive-by.

## External-model audit hand-off (owner's standing workflow)

The owner summons external critics (Hydrogen / Grok / Sonnet-class models) when the agent signals readiness. **Signal when**: full suite green across ≥5 consecutive runs, env-gated strict suites green, clippy 0 in ALL feature configs, live interop green, and all CRITICAL/HIGH findings closed — i.e. BEFORE layering new features (onion routing, async engine) on top of the audited core, so findings land on a stable base. Hand the critics `docs/AUDIT-REPORT.md` + `docs/SECURITY.md` + this skill — plus the repo's `docs/AUDIT-PROMPT.md` launch document when present (fixed zones, JSON output contract, severity-arbitration rules, out-of-scope list) so external reviewers follow the same contract as the internal fan-out. Before sending, rebind that launch document to the current HEAD — its zones, file lists, expected counts and env paths drift — and attach the verified squash artifact with its sha256 (see `external-audit-handoff`); the brief and the prompt must name the same commit. Ask for adversarial findings with reproducible cases only. Three independent generalist passes catch more than one — but they do not replace a human crypto specialist for proof-level review; say so in the hand-off note.

## Pin-verifier audits

- Require negative tests for BOTH wrong keyHash AND the `[evil_leaf, pinned_CA]` MITM (attacker chain = leaf signed by an evil CA + the real pinned CA appended; pin matches, only leaf-signature verification rejects). rcgen recipe for the evil chain lives in the `simplex-smp-wire-protocol` skill (SEC-01 pitfall).
- A flake fix is not CLOSED until the full suite is green in ≥5 consecutive runs (timing fixes re-roll, they don't disappear).

## Pitfalls learned (simplex-rs audit, 2026-11)

- One zone's subagent died after 64 min on "provider unresponsive" — its transcript held only file reads, zero findings; re-dispatch worked. Cap fan-out at 3-4 children per call.
- Auditors disagree on severity (same kem-panic was CRITICAL in one report, HIGH in another) — parent arbitrates.
- Docs-vs-code lies are real findings: keyHash documented as SHA-256(SPKI) but code hashes full cert DER — the code was right, the docs wrong.
- `grep -c` exits 1 on zero matches and can silently break `&&` chains — a "0 findings" can read as an error; use `|| true` or capture output.
