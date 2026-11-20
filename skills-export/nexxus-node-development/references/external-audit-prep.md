# External audit prep — NeXXus-Node

Recipe for handing the repo to an external auditor without leaking history and with a reproducible gate set.

## 1. Dependency audit

- Install `cargo-audit` once (`cargo install cargo-audit --locked`), run `cargo audit` from the workspace root.
- Every advisory that is transitive-only and accepted goes into `.cargo/audit.toml` `[ignore]` with its RUSTSEC id and a one-line reason; anything fixable is fixed by bumping the direct dependency that pulls it (e.g. arti 0.47→0.48 moved rsa/crypto-bigint/libsqlite3-sys off vulnerable versions).
- Record the run (crate count, vuln count, unmaintained warnings) in `docs/DEP-01-dependency-audit.md`.
- CI gate: `cargo audit` in `.github/workflows/rust-ci.yml` so it cannot regress silently.

## 2. Secret hygiene + distribution rule

- Scan full history: `git log -p | grep -nEi 'ghp_[A-Za-z0-9]{20}|github_pat_|bot[0-9]{6,}:[A-Za-z0-9_-]{30}|BEGIN [A-Z ]*PRIVATE KEY'`. Inventory any hits in `docs/DEP-03-secret-rotation.md` with commit ids; the owner decides revoke/rotate vs risk-accept — record the decision verbatim in that doc.
- If history ever contained a live secret: distribute ONLY a squash mirror. Recipe: `git clone <repo> /tmp/x && cd /tmp/x && git checkout --orphan squash main && git commit -m "squash: <project> RCx"` (or `git archive main | tar -x -C /tmp/auditor-copy && git init + one commit`), then re-run the secret scan on the copy — must be 0 hits. State the rule in `SECURITY.md` so nobody ships full history by accident.

## 3. Audit package (entry point first)

- `AUDITOR.md` (repo root): re-audit status, access rule (squash mirror only), quick start (test counts + exact commands), focus order mapped to the auditor's residual IDs, links to the docs below.
- `SECURITY.md`: reporting policy + distribution rule + owner risk-acceptances.
- `docs/THREAT_MODEL.md`: trust boundaries + residual section (each residual: what, why accepted, severity).
- `docs/audits/<date>-*.md`: every internal/external report + a response note mapping each finding ID to closed-by-commit or accepted.

## 4. Reproducible gates (CI)

`.github/workflows/rust-ci.yml`, one job per gate, all required:
- `cargo test --workspace`
- `cargo clippy --workspace --all-targets -- -D warnings` (desktop crate separately — it is NOT a workspace member, see SKILL.md phase gate)
- `cargo build --release --workspace`
- `cargo audit` (respects `.cargo/audit.toml`)
- wire fuzz + golden vectors: `cargo test -p nexxus-core --test wire_fuzz --test wire_vectors --release`

## 5. Golden wire vectors (cross-language parity)

- Generator example `crates/nexxus-core/examples/gen_wire_vectors.rs` writes `nexxus-vectors/NN_wire_frames_v2_v3.json` covering EVERY opcode in both v2 and v3 layouts — the shared source for the Rust parser and any TS/SDK client.
- Reader test `crates/nexxus-core/tests/wire_vectors.rs` round-trips every vector through the real parser — a wire change without regenerating vectors fails CI.

## 6. Responding to an audit report

For each finding ID in the report: either close it in code (commit, then verify the gate set) or record an explicit owner acceptance with rationale in THREAT_MODEL/SECURITY.md — never leave a finding unanswered. Write the response as `docs/audits/<date>-reauditN-response.md` with a status table (ID → closed-by / accepted) and the metrics at hand-off (test counts, clippy 0, audit 0 non-ignored). Destructive-method findings (missing confirm flag etc.) are fixed by making the method require `"confirm": true` — see SKILL.md API contract.

Re-audits are iterative: each new report gets its OWN response doc (`...-reaudit2-response.md`, `...-reaudit3-response.md`, …) chained from `AUDITOR.md`, even when the verdict is "approved, only Info residuals" — an approved verdict still gets a response mapping every residual ID to its disposition. Split residuals by nature: code-actionable (e.g. a missing confirm flag) → fix in the same session and cite the commit; documentable (e.g. external-backup mount choice) → one paragraph in the THREAT_MODEL residual section; operational (distribution rule, monitoring) → SECURITY.md/owner decision.
