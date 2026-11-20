# Audit response loop (NeXXuS-Node)

Recurring workflow when an external audit report arrives (as a file in `~/Downloads` or pasted in chat). Scope guard first: confirm the report targets NeXXuS-Node.

## Procedure

1. **Read the report fully.** Identify HEAD reviewed, verdict, and every finding/residual ID with severity.
2. **Map each item to a status** — one of: CLOSED (with commit + code evidence), risk-accepted by owner, documented (THREAT_MODEL/SECURITY), or actionable-now.
3. **Actionable items go to code first**: implement, add/extend tests, then the phase gate (workspace `cargo test`, clippy `-D warnings` = 0 in BOTH the root workspace and `nexxus-desktop`, live smoke if behavior touched). Conventions that audits keep re-checking: every destructive API method needs `"confirm": true`; destructive ops validate names/paths; secret-scan the staged diff before commit.
4. **Write the response doc** `docs/audits/<date>-reauditN-response.md`: table mapping every finding ID → status/evidence, metrics at that HEAD (workspace tests, desktop tests, clippy, cargo audit, fuzz), and the reviewer package pointer.
5. **Update THREAT_MODEL.md** residual section for anything design-level (accepted risks get a one-paragraph rationale, not just a link). **Operational caveats (Low/Info findings that stay open or change how the feature is operated) go to SECURITY.md / USER_GUIDE.md in the same commit as the code** — e.g. "release binaries are produced from the squash-mirror pipeline", "onion API address = secret equal to the API token", "download is https-only, loopback-http for tests" — so the next auditor reads them without re-finding them.
6. **Update the plan doc** by grepping the code for the named symbols — mark DONE only what is verifiably in code, never from memory.
7. **Commit + push**, then verify `git rev-parse HEAD origin/main` are equal and the tree is clean before telling the user "pushed".
8. **Distribution stays squash-mirror only** while DEP-03 is risk-accepted: build via `git archive main | tar -x -C <dir>` + single commit; scan with STRICT secret patterns (real token shapes like `\d{9,10}:[A-Za-z0-9_-]{35}`, `ghp_[A-Za-z0-9]{36}`) — prose in docs that merely names the pattern prefixes (`ghp_…`) is a false positive, don't chase it. Tagging/pushing the release tag is the OWNER's action; the agent prepares the squash repo locally and reports the path.

## Pitfalls

- When the owner says a project is "still in development / not finished yet", that is a map of unfinished work, not a bug report: classify every observation as **broken** (regression of something that worked), **dead** (written but not wired in), or **unbuilt** (planned in the roadmap, not implemented) — and never report an `unbuilt` item as a defect. The plan doc (`docs/plans/*evolution*.md`) is the source for what is unbuilt.
- Answering the auditor from memory instead of code — always grep the symbol first.
- Closing a finding in prose only; if it is code-actionable it must be a code commit referenced in the response.
- Letting a new feature weaken the audit baseline (rate limits, nonce binding, confirm flags, zeroize) — the roadmap (`docs/plans/2026-11-12-evolution-post-rc1.md`) §7 declares the audit-closed set as the untouchable baseline.
- **Signed-download findings recur in two shapes — close both in code, not docs**: (1) anti-rollback: a validly signed OLD artifact is still dangerous if re-served, so the updater must refuse install when the candidate's version is not STRICTLY greater than current — probe the signature-verified candidate binary with `--version` and compare semver tuples (`check_not_downgrade`); (2) supply-chain via host tooling: download in-process (ureq+rustls) instead of shelling out to `curl`, and validate the URL scheme (https only, plain http loopback-only) with a size cap. Both belong in `update.rs` with unit tests, plus a live loopback-server probe.
- **"Trust-on-first-use" fields inside signed envelopes** (e.g. a self-declared `registry_pub` in the bootstrap list) need an optional operator pin in config (`bootstrap_registry_pub` in node.conf / env) — mismatch rejects BEFORE storing, with a structured log event.
- **Bulk/powerful API methods get the same `{"confirm": true}` gate as destructive single-object ones** — `node_gc`, `node_policy_apply` included; add a negative e2e check (call without confirm must error) right next to the positive one.
- **proptest ranges must cover the interesting region**: with `any::<u64>()` on vesting days, ~every case is fully vested and the burn path never runs — constrain to `0..LOCK*2`. And don't assert `x <= i64::MAX` on an i64 (clippy `absurd_extreme_comparisons` under `-D warnings`).
