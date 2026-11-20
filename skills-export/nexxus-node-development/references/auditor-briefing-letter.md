# Auditor briefing letter (NeXXuS-Node)

Class of task: the owner asks for a letter to the auditors with (a) the current state of the project, (b) tasks for them — what to look at first, (c) what no longer needs re-audit.

## Who the auditors are

They are AI agents (Grok, Claude/Колян, Женя), NOT email recipients. «Письмо аудиторам» therefore means a **markdown document**, not SMTP. There is no mail transport configured for this project — do not spend the session hunting for one.

## Procedure

1. **Re-verify the metrics before writing anything.** Run the gate set live and capture the RAW output to files (never a `tail`/`grep` slice — see the undercount pitfall in SKILL.md):
   - `cargo test --workspace` → full log; sum every `test result:` line
   - `cargo clippy --workspace --all-targets -- -D warnings`
   - `cd nexxus-desktop/src-tauri && cargo test --bins` + `cargo clippy --all-targets -- -D warnings` (desktop is a SEPARATE crate — its count is NOT in the workspace total)
   - `python3 scripts/e2e_smoke.py` → the check count is in its own summary line
   - live system: `systemctl --user is-active nexxus-node.service`, `ss -ltnp` on the API port, and the 401-without-token / 200-with-token probe
2. **Re-read the previous audit docs** (`docs/audits/*`, `docs/plans/*post-audit-plan.md`) and the re-audit verdicts to build the «already closed / do not re-audit» list from finding IDs, not from memory. The durable baseline lives in the plan doc's «audit-closed set».
3. **Write the letter to `docs/audits/<date>-auditor-briefing.md`** (committed to the repo, so it travels with the code) with this structure:
   - суть за 30 секунд — what changed since the last audit and where the real risk now sits
   - verified metrics table — each row is a command whose output you just read
   - закрытые дефекты — table of symptom → root cause → fix
   - **задачи аудиторам по приоритету** — P0 (look first) / P1 / P2 / P3, each item naming concrete files, the concrete question, and why it ranks there
   - **что повторно проверять НЕ нужно** — the closed baseline, with the reason each item is excluded
   - как проверять — copy-pasteable commands + doc reading order
   - честный список нереализованного — explicitly separate «не сделано» from «не проверено»
4. **Keep the repo's audit-package in sync in the same commit** (`docs/audit-package/README.md`): stale test counts there contradict the letter and cost the auditor's trust. Fix the numbers and add any caveat that changes how they should verify (e.g. a test that touches live system state).
5. **Commit + push**, then verify: `git status -sb` clean and `git rev-parse HEAD origin/main` equal.
6. **Deliver as a document attachment** through the cathedral profile — `hermes --profile cathedral send --to telegram:<chat>:<topic> "MEDIA:/absolute/path.md"`; success is the literal word `sent` (see the `send-report-to-bot` skill for the profile/topic details and its pitfalls).

## Pitfalls

- **Never state a metric you did not just read from a full log.** A `tail -60` of cargo output undercounts the workspace total by ~100 tests; a stale number in a letter to auditors is exactly the «недоказанное утверждение» the owner forbids.
- **A «defect fixed» claim needs the symptom's evidence, not just the diff.** If you fixed a noisy alert, prove the noise is gone by counting events in the live journal over a window (e.g. `journalctl --user -u nexxus-node.service --since '-10 min' | grep -c por`) — not by re-reading the code that now skips the branch.
- **Distinguish «отключено флагом» from «починено».** When a check is disabled because the underlying defect is unfixed, say both: the flag name, the default, and that the root defect remains open — and hand that open defect to the auditors as a task rather than letting it look closed.
- **A test that mutates live system state is itself an audit finding.** If a test in the repo stops/starts the real systemd unit or touches the real store, it (a) breaks the verification the auditor is asked to trust, (b) can kill a running node mid-session — say so explicitly in the letter AND in the audit-package README, and list it as a P0 task.
- **Every task must name the file and the question.** «Проверь безопасность» is unactionable; «`nexxus-desktop/src-tauri/node_unit.rs`: юнит генерируется из пользовательского конфига и пишется как `Environment="KEY=VALUE"` — проверьте инъекцию через значения конфига» is actionable.
- **Never re-open the audit-closed baseline without a reason.** Listing it explicitly saves the auditor a cycle — but only if the exclusion is accurate; re-verify the finding IDs against the plan doc, and if a baseline item was touched since the last audit, move it out of the «не нужно» list instead of hiding it.
- **Distribution stays squash-mirror only** while DEP-03 is risk-accepted — the letter is a working document for the auditors, not a release artifact; do not attach secrets, tokens, or full git history.
