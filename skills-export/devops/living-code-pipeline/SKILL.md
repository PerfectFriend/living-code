---
name: living-code-pipeline
description: Use for Living Code routing, cron stages, model switches, and repository publication with three-language localization.
version: 1.3.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [living-code, pipeline, cron, supervisor, model-routing, local-judge, conveyor, queue, promotion]
    related_skills: [godmode-coder, super-coder, test-driven-development, systematic-debugging, obsidian-graph-engineering]
---

# Living Code Pipeline Skill

This skill encapsulates the 4-hour cyclical workflow that drives the GodModeCoder ecosystem, including evolution of projects, monitoring, deployment, and backup. It defines the sequence of cron jobs, model assignments, and monitoring responsibilities to ensure only one heavy reasoning agent runs at a time, preventing overload and model drift errors.

## When to Use

Use when you need to:
- Understand the sequence and timing of Living Code cron jobs
- Switch the protocol model or provider across the engine, wrappers, cron registry, roster, and live Hermes config
- Integrate a local model as a judge while preserving existing utility contracts
- Install optional warm inference without making it a hard dependency
- Troubleshoot failures in the pipeline (e.g., model drift, sync issues)
- Add or remove a stage in the pipeline
- Review the monitoring and telemetry provided by the living-code-supervisor

## Pipeline Overview (4-hour cycle)

The pipeline executes in a strict sequence with only one heavy reasoning agent active at a time. Lightweight tasks (no_agent or short-prompt roles) can run in parallel. Model routing is system-wide: every remote role uses the approved protocol pair, so the distinction between stages is scheduling and prompt depth, not a second hidden model.

| Time in Cycle | Job/Stage | Description | Routing |
|---------------|-----------|-------------|---------|
| T+0min        | **LV-cycle-start** | Cycle start: promotion check, git sync, health checks, chronicle, briefing | Protocol model / no_agent |
| T+0-60min     | live-code-coder-sequence | Runs ONE coder project for ~1h (10 subcycles). Projects rotate: superguard → elemental-life → cybertarot → elemental-life-2. | Protocol model |
| T+10-50min    | living-code-encrypted-comm | Encrypted Comm round-robin every 10min (5 agents share state). | Protocol model |
| T+55min       | living-code-professor-sync | Parallel sync to 4 projects. | Protocol model |
| T+55min       | living-code-textbook-learning | Professor studies one topic, deep research, saves to KnowledgeBase. | Protocol model |
| T+60-70min    | living-code-filter-overlord | Scans session folders, classifies components (FROZEN/READY/ARCHIVED). Triggered by coder completion. | Protocol model / no_agent |
| T+75min       | living-code-banner-deploy | Deploys banners for READY components (after Filter Overlord). | Protocol model |
| T+80min       | living-code-dj-studio | Generates audio/music for READY game components. | Protocol model |
| T+85min       | living-code-holy-deploy | Final builds: Android, iOS, Desktop, Telegram Bot. | Protocol model / no_agent |
| T+90min       | living-code-flash-backup | Backup skills, GodModeCoder, vault to flash drive and create git bundles. | Protocol model / no_agent |
| T+95min       | living-code-supervisor | Analyzes telemetry, tunes protocol, generates reports and diagrams. | Protocol model / no_agent |

### Background Jobs (run independently, not counted against agent limit)
- living-code-pulse-watchdog (hourly)
- living-code-extinction-check (daily 03:00)
- graph-pulse-export (every 4h)
- living-code-vault-git-sync (daily 04:00)
- backup-skills-to-flash (daily 03:00)
- LLM Keys Monitor (every 30min)

### NEW: Queue/Conveyor System (promotion flow)
| Schedule | Job | Description |
|----------|-----|-------------|
| **10 * * * *** | **LV-promote-check** | Hourly check: if any active project has `completion_pct >= 100` and `hot_files == 0` in STATE.json → promote to CompleteProjects, pull next from QUEUE.json | no_agent |
| **0 */4 * * *** | **LV-cycle-start** | 4-hour cycle start: promotion check (Phase 0), git pull all repos, Tailscale mesh, model registry, chronicle, encrypted_comm briefing | no_agent |

**Conveyor Logic:**
1. Coder completes project → updates STATE.json (`completion_pct=100`, `hot_files=0`, `ready_for_publish=true`)
2. LV-promote-check (hourly :10) or LV-cycle-start (4-hour :00) detects readiness
3. Project moved: `LivingCode/Projects/X` → `CompleteProjects/X_YYYYMMDD_HHMMSS`
4. Next project pulled from `QUEUE.json` (priority order) → copied from `Backup/Projects/` or git cloned
5. New project gets `STATE.json` (0% complete) + empty `PLAN.md` → added to `active` list
6. Event logged to `agents/journal.md` with structured `[PROMOTION EVENT]` marker

## Model and Judge Assignment

Treat model routing as a system-wide invariant, not a per-file edit.

- **Remote protocol policy**: one approved `(model, provider)` pair for all remote roles. Current repository policy is `nvidia/nemotron-3.5-super-vl-120b-a12b` via `nvidia`. The retired model `nvidia/nemotron-3.5-lightning-30b-a3b` is banned by owner mandate: it destroys code (empty strings, brackets, hallucinated comments instead of real ones). Any role or wrapper passing lightning is a defect — destroy it everywhere before committing.
- **Role differentiation**: distinguish roles with prompts, skills, tools, timeout, and budget. Do not hide alternate remote models in wrapper arguments, fallback pools, roster checkers, or live cron pins.
- **Local judge**: Laya is a local decision component, not a remote fallback. Keep the bridge cold-path-capable; a warm service may be installed but must remain disabled unless the owner explicitly enables it.
- **Single source of truth**: keep the repository registry, wrappers, allowlists, roster snapshot, live Hermes config, live cron pins, the session compressor (`compression.compressor_model`), and MoA presets on the same pair.

Before changing policy or adding the local judge, follow `references/model-routing-and-local-judge.md`.

## Self-HPO cycle (H-step / P-step)

The harness (`jobs.json`, role prompts, skills, model pins) and the agent policy (what each role does per run) are separate layers and evolve on different loops:

- **H-step (harness optimization):** one role — `LV-harness-opt` (formerly `LV-supervisor`) — reviews attempt logs, `check_roster` results, and `l3_critic` verdicts once per day (hour `:45`). It rewrites `jobs.json` and role prompts to fix recurring failures (rc=75, stale, timeout chains). Output: `reports/harness-opt-*.md` + commit in `orchestration/jobs/jobs.json`.
- **P-step (execution):** every coder/artist/musician/producer runs by the current prompt; result is recorded in its off-report; the next slot reads the previous off-report and corrects.
- **Gate:** the cycle is successful only if — per 24h — 0 new `stale/unresponsive`, all 4 project cron jobs green, and ≥1 release artifact produced.

## A-Evolve: 3-layer protocol evolution

Layer 1 — Task-harness: `orchestration/jobs/jobs.json`, `~/.hermes/config.yaml`, role prompts, `agents/templates/`. Lives in the repo under version control.
Layer 2 — Evolver: `living_code_agent_wrapper.py` + `check_roster.py` + the cron scheduler. Cycle: model call → off-report → check → commit.
Layer 3 — Meta-evolver: `LV-harness-opt` extends into editing `living_code_agent_wrapper.py`, `cycle_close.py`, `l3_critic.py`. Output: PR in `orchestration` + Lord review.

## l3_critic deterministic gate

Before every coder commit, run `python3 <scripts>/l3_critic.py <deliverable> <criteria>` → verdict `stabilen` / `regress` / `nuzhna_rabota`.
- `stabilen` → commit
- `regress` → do not commit, fix code, re-run check
- `nuzhna_rabota` → note in off-report that rework is needed
This is the cycle-closing gate: a deterministic reconciliation of the agent's numeric claims against machine-readable facts (actual test run, defect registry). Absence of data counts as FAILURE, not success. Never wire a linter or self-report as the cycle gate.

### Owner verification law (standing rule)
After any edit anywhere — config, cron, script, prompt, wrapper — verify the result before declaring the work done: read back the changed file, grep for the old value, run `py_compile` on Python files, and exercise the affected path live. Do not claim a result; prove it. Undetected empty strings, unclosed quotes, or silent model drift are treated as defects, not completed work.

## Auto-release

When the Lord (`LV-lord-of-code`) issues verdict `ГОРЯЧИЙ` for a project and `l3_critic` returns `stabilen`, `LV-producer` automatically:
1. Tags the commit `vX.Y.Z`
2. Copies APKs to `~/apkexport/` as `<project>-vX.Y.Z-<имя>.apk`
3. Writes `reports/release-<project>-vX.Y.Z.md`
4. Pushes the tag

No human confirmation is needed. If verdict is not `ГОРЯЧИЙ` or `l3_critic` is not `stabilen`, the release is skipped and the off-report states why.

## Telegram delivery from role prompts

All report delivery in role prompts and wrapper scripts goes via `curl` + Telegram Bot API (`sendDocument`), NOT through `hermes send` or `--profile cathedral`. The Hermes gateway may be blocked from self-restart; bypass it entirely.

Primary bot: **GodModeCoder** (owner preference, token at runtime from the profile's `.env`). Fallback bot: **Cathedral** (8883516682, stable under load) — use it when GodModeCoder returns HTTP 429 Too Many Requests.

Replace every `hermes send --to telegram ... MEDIA:<path>` with:

```bash
curl -s -X POST "https://api.telegram.org/bot<TOKEN>/sendDocument" \
  -F chat_id=-1004431090317 \
  -F message_thread_id=252 \
  -F caption="Отчёт <role>" \
  -F document="@/home/thomas/LivingCode/reports/<file>.md"
```

Send one file at a time with pauses between requests; on HTTP 429 wait `retry_after` seconds then retry the same file. Reports go as Markdown files (documents), never as raw text. Do not print bot tokens in output; read them at runtime from the profile's `.env`. When switching bots, update every wrapper, prompt, and script that hardcodes a token — grep for the old token must return zero matches.

## Cron Job Configuration

Use the current Hermes CLI rather than legacy `cronjob update` syntax:

```bash
hermes cron edit <job_id> --model minimaxai/minimax-m3.1-flash --provider nvidia
hermes cron list
```

For the global route and fallback chain:

```bash
hermes config set model.default minimaxai/minimax-m3.1-flash
hermes config set model.provider nvidia
hermes fallback --help
hermes fallback list
```

The `hermes fallback add`/`remove`/`clear` and `hermes moa configure` verbs are interactive TTY pickers, and `fallback add` refuses a deployment identical to the primary — for agent-driven edits of fallback, MoA, and compressor contours use `hermes config set` with nested paths; exact key shapes are in `references/model-routing-and-local-judge.md`.

Do not hand-edit `~/.hermes/config.yaml` or `~/.hermes/cron/jobs.json`; the CLI owns their schema and migrations. Treat `model_snapshot` and `provider_snapshot` as archival fields unless current Hermes source proves otherwise: effective routing comes from an explicit per-job pin or the current global config. Verify the effective route with `hermes cron list`, not by inspecting snapshot names alone.

## Protocol-Wide Model Switch

1. Confirm the candidate pair with a live request that checks HTTP status, non-empty content, tool-call behavior when required, and any capability the protocol depends on.
2. Work from an isolated worktree when the primary checkout contains unrelated edits. Stage and commit only files changed for the switch.
3. Write invariant tests first: every active routing layer must resolve to exactly the approved pair, and wrappers must not carry hidden model arguments.
4. Update the engine allowlist/fallback pool, roster checker, repository cron registry, wrapper invocations, roster snapshot, Hermes config, fallback list, compressor model, MoA presets, and live cron pins as one change.
5. **Retire the old model everywhere.** Grep the entire repo, `~/.hermes/`, and all wrapper/prompt/script files for the old model id. Zero matches must remain in active routing layers (historical entries in `detail`/`last_error` logs are archival, not active).
6. If a decision utility depended on a capability the new remote model lacks, preserve its public contract and adapt the backend to the local judge. Never fabricate capability data.
7. Merge the repository change before switching live routing; a worktree edit does not affect the live symlinked runtime.
8. Verify by reading back config, fallback, and cron state, then exercise a real role, a tool call, and the local-judge cold path.

Detailed layer map, test shapes, and verification commands: `references/model-routing-and-local-judge.md`.

## Monitoring and Telemetry

The `living-code-supervisor` job runs at T+95min and:
- Queries all cron jobs via `hermes cron list`
- Analyzes success/failure/never-run status for the previous cycle
- Generates a Markdown report with a Mermaid Gantt chart visualizing job timings and statuses
- Sends the report as a media attachment to Telegram (to avoid spam filters)
- Optionally exits with error code if any critical jobs failed, alerting the user

## Professor/Searcher Knowledge Pipeline (Current State)

The Searcher → Professor knowledge flow is now optimized:

| Agent | Schedule | Current Behavior | Status |
|-------|----------|------------------|--------|
| **Searcher** (LV-searcher) | `50 * * * *` (every hour at :50) | Finds AI/Code trends, writes to Vault Учебник.md with 🔴 markers | ✅ Operational |
| **Professor** (LV-professor) | `*/30 * * * *` (every 30 min) | Reads Vault Учебник.md, studies ALL 🔴 topics per run, changes to 🟢, writes to `knowledge-base/` | ✅ **Fixed** — batch processes, no backlog |

**Knowledge exchange mechanism**: File-based via Vault Учебник.md → `knowledge-base/` → `journal.md`. No active broadcast to running sessions.

### Knowledge Source Consolidation
- **Primary**: `/home/thomas/Documents/ObsidianVault/Учебник.md` — single source of truth (316 lines, all topics 🟢)
- **Deprecated**: `/home/thomas/GodModeCoder/Учебник.md` — outdated
- **Deprecated**: `/home/thomas/LivingCode/textbook/` — legacy directory format

## Pitfalls and Troubleshooting

- **Partial model switch**: Changing only the engine allowlist leaves live cron pins, wrapper arguments, roster gates, or Hermes fallback entries on another model. Inventory all routing layers before editing and assert the invariant across them.
- **Grep false positives**: Repository-wide model searches include documentation, historical maps, and dead-model registries. Classify each hit as active routing, archival history, or prose before treating it as a defect.
- **Read-only inspection**: Prefer `read_file`/`search_files` over terminal scripts for inspection — terminal commands can each gate on the owner's approval, and large output (cron lists, job transcripts, diffs) truncates; redirect anything big to a scratch file and read it back. Never start a search pattern with a dash: it is passed to ripgrep as a flag — escape it (`\-\-model`) or match the bare token.
- **Approval batching**: Each terminal command can cost one owner approval — run multi-job live switches (N × `hermes cron edit`, config sets) as one shell-loop script. An approval-timeout block is a hard stop: ask, never retry and never reach the same outcome by another path.
- **Duplicate fallback retry**: A one-model policy must not put the same pair into the engine twice; deduplicate the chain and let a failed attempt terminate cleanly.
- **Capability regression**: `logprobs` and similar provider features are not interchangeable with a plain confidence value. Keep the decision utility's CLI stable and move the verdict to the local judge rather than silently changing its semantics.
- **Optional warm service becomes mandatory**: Installation may provide a warm unit, but the bridge must still work when the service is stopped and the unit must not be enabled by default.
- **Unrelated dirty worktree**: Never stash, reset, stage, or commit foreign edits. Use a dedicated worktree and explicit file paths. The live runtime is the primary checkout behind the `~/.hermes/scripts` symlink — deploy into it after committing, and when a dirty primary file overlaps your branch edit, three-way merge that file by hand (`git merge-file`: primary working copy as ours, merge-base blob as base, branch blob as theirs) instead of stashing.
- **Model drift errors**: Inspect the job's effective route with `hermes cron list`. Clear or update legacy snapshots only when current Hermes source or the CLI confirms they affect routing.
- **SSH/permission errors**: Jobs that interact with Git (e.g., vault_git_sync) require valid SSH keys loaded into the agent. Ensure `ssh-add` has been run for the relevant key.
- **Path issues**: All paths should be resolved via the unified path resolver (`/home/thomas/.hermes/scripts/paths.py`). Avoid hardcoded Windows or absolute paths.
- **Overlapping heavy agents**: Ensure only one long-running reasoning stage runs at a time; the sequence above guarantees this. If you adjust timings, verify no overlap.
- **Flash drive not found**: The backup-skills-to-flash job expects a flash drive mounted at a specific location; update the script if your mount point differs.
- **Conveyor edge cases**: If queue is empty when promotion triggers, active slot stays empty until next project added. If multiple projects complete simultaneously, promote_check processes them sequentially in active list order.
- **Script robustness**: Always check for executable existence before invoking them in scripts (e.g., `if [ -x "/path/to/python" ]; then ...`). Provide fallbacks to system executables when virtual environment paths may not exist. Use `command -v` or `[ -x "$path" ]` checks to prevent hard failures.

## Repository Publication with Localization

Publish a Living Code Protocol repository on GitHub with full three-language documentation (Russian, English, Spanish), Grok illustration prompts, and all phase reports.

### Trigger
Use when the protocol documentation, reports, and prompts are ready for public repository publication and the user wants a clean, localized repo without references from other sessions.

### Procedure

**1. Audit for cross-session contamination before committing.**
- Grep all Markdown, docs, and script files for references to other sessions/projects (e.g., `NeXXus-Node`, `Nexus Node`, `living-code-protocol` URLs pointing to the wrong remote).
- Replace any foreign remote URLs with the correct Living Code Protocol remote (`https://github.com/PerfectFriend/living-code-protocol.git`).
- Replace any `git clone .../NeXXus-Node.git` or `cd NeXXus-Node` occurrences with `living-code-protocol`.
- Why: two sessions can leak into one working tree; pushing to the wrong repo publishes another session's artifacts under this project's name.

**2. Build the three-language documentation set.**
- `README.ru.md`, `README.en.md`, `README.es.md` — badges, architecture, quick start, Grok prompts section, contributing, license, acknowledgments.
- `docs/CATHEDRAL_AUTONOMOUS_CODE_MACHINE.{ru,en,es}.md` — full technical documentation of Cathedral Code Machine protocol.
- `docs/USER_GUIDE.{ru,en,es}.md` — practical user guide.
- Every doc must carry the same structure and cross-links in all three languages. Do not publish a language variant that lacks a section present in the others.

**3. Set up the Grok illustrations folder.**
- `images/README.md` — describes the image structure (banner-main, banner-footer, phase-0 through phase-5, receipt-log).
- `prompts/grok/illustration-prompts.{ru,en,es}.md` — 9 prompts adapted from GodModeCoder (`GodModeCoder_Banner_Prompts.md`), cyberpunk + Van Gogh + Gaudi style, neon typography, cosmic swirls.
- The images folder starts empty; Grok renders the images and they are placed here by the user or a later step.

**4. Configure `.gitignore` for Living Code Protocol.**
- Include `orchestration/` scripts (they are part of the protocol).
- Exclude `Projects/*/`, `CompleteProjects/`, `*.apk`, `*.aab`, `.hermes/`, `__pycache__/`, `node_modules/`, `.env`, `*.key`, `*.pem`, IDE dirs, logs, scratch.
- Large binaries live in `~/apkexport`, never in the repo.

**5. Set the git remote correctly.**
- Remove any stale remote (`git remote remove origin`) before adding the correct one.
- Add `origin = https://github.com/PerfectFriend/living-code-protocol.git`.
- Verify with `git remote -v` before pushing. A forced push to the wrong remote is destructive and hard to undo.

**6. Stage and commit only protocol files.**
- Stage: READMEs, LICENSE, `.gitignore`, `docs/`, `prompts/grok/`, `images/`, `reports/phase-*.md`, `reports/super-supervisor-*.md`.
- Do NOT stage `orchestration/` as a submodule — it is a nested git repo. Add its individual scripts if they belong in the protocol repo, or leave it out entirely.
- Do NOT stage `Projects/`, `artifacts/`, `events/`, `textbook/`, `knowledge-base/`, `nodes/`, `cache/` — these are runtime artifacts, not protocol docs.
- Commit with a message describing the publication phase and the three-language scope.

**7. Push to the correct remote.**
- `git fetch origin` first, then `git rebase origin/main` if the remote has new commits.
- If a corrupted ref blocks fetch (e.g., `main.bak.bak.bak`), remove it from `.git/refs/remotes/origin/` and retry.
- Push with `git push -u origin main` (or `--force` only when replacing an intentionally superseded state — owner approval required).

### Pitfalls
- **Nested git repo**: `orchestration/` has its own `.git`. `git add orchestration/` creates a gitlink, not the files. Either `git rm --cached orchestration` and add individual scripts, or use `git submodule add`.
- **Force-push to wrong remote**: always verify `git remote -v` and `git log --oneline origin/main -1` after fetch before pushing.
- **Corrupted remote ref**: if `git fetch` fails with `bad object refs/remotes/origin/main.bak.bak.bak`, delete the broken ref file directly from `.git/refs/remotes/origin/`.
- **Missing language variant**: publishing RU but not EN/ES breaks the localization contract. All three READMEs and all three docs files must exist together.

## References

See `references/model-routing-and-local-judge.md` for the system-wide model-switch workflow, routing-layer map, invariant-test shapes, live switch procedure, and local-judge integration contract.
See `references/conveyor-system.md` for the queue/conveyor promotion system (QUEUE.json, STATE.json, promotion flow, scripts).

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/promote.py` | Core promotion logic - callable manually: `python promote.py project-name` |
| `scripts/promote_check.py` | Cron wrapper - exit 0 if promoted, 1 if none, 2 on error |
| `scripts/generate_state.py` | Generates STATE.json from PLAN.md + evolution summaries + file mtimes |
| `scripts/cycle_start.py` | Full cycle start with Phase 0 promotion check |

See `references/conveyor-system.md` for full script details and testing procedures.

## Example Usage

To view the pipeline configuration for a specific job:
```bash
hermes cron list | grep <job_name>
```

To change a job to use the approved protocol pair:
```bash
hermes cron edit <job_id> --model minimaxai/minimax-m3.1-flash --provider nvidia
```

To run the supervisor manually for testing:
```bash
/home/thomas/.hermes/scripts/wrappers/living-code-supervisor.sh
```