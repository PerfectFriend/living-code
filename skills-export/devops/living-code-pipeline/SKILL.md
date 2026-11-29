---
name: living-code-pipeline
description: Use for Living Code cron stages, model routing, conveyor.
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

## Pipeline Overview (target stage map)

This is the intended stage map, not a snapshot of the live registry — several stages may not be registered yet. Verify what actually runs with `hermes cron list` before planning work on a stage, and treat a missing stage as unbuilt rather than broken.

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

### Conveyor System (owner's folder semantics — authoritative)
| Folder | Role |
|--------|------|
| `LivingCode/Projects/` | **Queue** of projects. The next project is taken from here. |
| `LivingCode/Project1..Project4` | **Working slots** of the current development (4 concurrent slots). |
| `LivingCode/CompleteProjects/` | **Released** projects: 100% cold code + final accompanying documentation. |

| Schedule | Job | Description |
|----------|-----|-------------|
| **10 * * * *** | **LV-promote-check** | Hourly conveyor run: release ready slots, refill freed slots from the queue | no_agent |
| **0 */4 * * *** | **LV-cycle-start** | 4-hour cycle start: promotion check (Phase 0), git pull all repos, Tailscale mesh, model registry, chronicle, encrypted_comm briefing | no_agent |

**Conveyor logic:**
1. A slot is releasable only when all three hold: `completion_pct == 100`, **100% cold code**
   (after a freeze: no source file marked `# HOT` and none modified after the freeze stamp
   `state/freeze/<project>.json`; before any freeze: no file changed inside the cold window),
   and the Lord's verdict `ГОРЯЧИЙ` — read from the machine verdict `state/verdicts/<project>.json`
   (written by the deterministic gate inside `lord_of_code.py`), with `reports/lord*.md` prose only
   as a fallback. Missing data = not releasable, never "assumed ready".
2. Release: the working folder moves to `CompleteProjects/<project>_<timestamp>/` together with
   a final accompanying dossier (composition, code/doc line counts, structure, tests, verdict,
   git history, how it reached release).
3. The released project is **deleted from `Projects/`** so the same work is never repeated.
4. The freed working slot receives the next queue project — the **largest by amount of code and
   documentation** (score = code lines + documentation lines) — copied into the working folder.
5. The queue is refilled from the `QUEUE.json` catalog (by priority) when it cannot cover the slots.
6. Slot→project identity lives in the manifest `LivingCode/CONVEYOR.json` plus a `.queue_source`
   marker written into the working folder; the event is logged to `agents/journal.md` as
   `[PROMOTION EVENT]`.

Full procedure, commands, release criteria and the end-to-end test: `references/conveyor-system.md`.

## Model and Judge Assignment

Treat model routing as a system-wide invariant, not a per-file edit.

- **Remote protocol policy**: every remote role takes its model from `orchestration/rotation.json` — either a frozen `scheme` (role → model, the measured best assignment) or a per-sprint rotation over the NVIDIA pool ordered by the owner's rating (laguna → mistral → step-5 → minimax). A scheme value may be a bare model id (provider = the file's `provider`) or an object `{"model": ..., "provider": ...}` for a role that runs on another provider — that is how a role is pinned to the free tier (`nous`) inside a scheme whose default provider is `nvidia`. Wrappers pass the literal `ROTATE`; the engine resolves role → model per sprint and prints the choice, so the effective route is never hidden in prose. Read the live values from `rotation.json` plus the engine's `_NVIDIA_PREF` — this skill's ordering is context, not the source of truth. Recipe: `references/role-model-rotation.md`. The retired model `nvidia/nemotron-3.5-lightning-30b-a3b` is banned by owner mandate: it destroys code (empty strings, brackets, hallucinated comments instead of real ones). Any role or wrapper passing lightning is a defect — destroy it everywhere before committing.
- **Role split (owner decision, 22.11.2026): no local llama models in the protocol.** Coders and the quality-check stack both run in the cloud NVIDIA stack; the only local component left is the Laya judge bridge. The fallback chain is declared in the engine (`FREE_POOL` plus the nvidia tail of `ALLOWED_PAIRS` / preference map) — read it there, never restate it in prose.
- **The requested pair is always first in the chain.** Build the chain as `[requested] + cloud_tail`; never gate inclusion on membership in `FREE_POOL` — a test like `want in FREE_POOL` silently drops the requested model, the run continues on another pair and still reports success, so the drift is invisible unless the chain itself is printed.
- **The cloud tail is ordered by the owner's rating and nothing else.** Sort it by the rating table the owner supplies, highest first, and exclude models that are not for the role class (translation, calibration, physics) even when their rating is high. Do not merge `FREE_POOL` back into the sorted tail — insertion order then places a lower-rated model ahead of a higher-rated one.
- **A measured free tier may close the chain.** After the rated cloud tail the engine may append a FREE tier (Nous Portal `:free` models — re-verify the current roster with the free-model scan, it rotates). Rules: (a) the free tier is the last resort, never the head of the chain; (b) free models are served under their OWN provider (`nous`), so the engine needs a provider→profile entry for it and the chain must carry `(model, provider)` pairs, not bare model ids; (c) the `:free` suffix is part of the id and is provider-scoped — the same id under another provider is a different route; (d) free models may be pinned only to small mechanical roles (digest/summary), never to the deep roles; (e) prove the route end-to-end through the engine before counting the model as available — a raw probe returning 200 does not prove the engine's receipt check accepts it.
- **The protocol has phases: discovery is free, production is paid.** Owner rule: tokens spent on *training* the protocol are wasted money. `rotation.json.phase` is `training` or `production`; in `training` with `free_first: true` the roles in `free_roles` run on the free tier and `premium_roles` stays empty. Switching to `production` is a decision against recorded criteria (`rotation.json.switch_criteria`: ≥3 successful runs per role×model pair, a scheme that survived a sprint, outcome metrics present, a premium-vs-free A/B on a small share of sprints, the owner's explicit word) — not a mood. Reason: an expensive model must be justified by the measured outcome, not by enthusiasm.
- **A frozen scheme must keep being challenged.** Keep a small share of runs (`shadow_rate`, `shadow_models`) on a measured alternative, otherwise the data stream dries up and the assignment stays frozen on its first lucky measurement and can never improve. Bind the lottery to the **sprint index**, not to the launch second: slots start in the same second every cycle, so a per-second draw returns the same verdict forever. The shadow alternative must itself fit the role's window, else the shadow only produces timeouts.
- **Fitness is the outcome, not a proxy.** Score what happened *after* the release (time to release, post-release regressions, rework), not report size or artifacts-checked alone — a proxy gets optimised, so the protocol converges on beautiful reports instead of working code. Write the release outcome to `state/outcomes.jsonl` at release time; until a real outcome source is wired, treat the ranking as provisional.
- **Prove a free model can do the role's work before moving the role onto it.** An HTTP-200 probe proves reachability, not capability: give the model the smallest real task of that role and check the artefact with your own test. Check the test itself too — pytest collects only `test_*` functions, so module-level `assert`s produce "no tests ran", which is a harness bug and not a failing model. Free-tier capability measured this way: correct code in ~25 s on a bounded task, but an unreliable agentic loop (a second run hung past 420 s) ⇒ free tier fits bounded single-shot roles, not open-ended ones.
- **No local fallbacks in this protocol.** Owner decision (22.11.2026): local llama models were removed from Living Code because llama hung the machine — one server with a 256k context held 8.42 of 8.59 GB VRAM of the Radeon 780M and left ~2 GB RAM for the whole system. The stack is cloud-only and ordered by the owner's speed/rating table (Poolside Laguna XS 2.1 → Mistral Large 4 → Step-5 Preview → MiniMax M3.1 Flash → Muse Glimmer 30B; translation/calibration/physics models are excluded as not-for-code). Do not re-add llama services, local aliases, `provider: custom` routes or local model files to Living Code without a fresh explicit owner instruction.
- **Pool membership is reversible.** The owner curates the pool after reading about models, so re-admitting one means restoring it in the same change across the engine allowlist, the dead-model list, the roster gate allowlist, the Hermes provider catalog and the reasoning overrides. Only the owner-mandated bans are permanent.
- **Local llama models were removed from Living Code on 22.11.2026** (owner: «надоело, как llama вешает компьютер»): llama servers stopped and their systemd units deleted, local aliases and the `custom`/`custom-clef` providers unset from the Hermes config, the 5.8 GB clef GGUF deleted from `LivingCode/models/`, coders re-pinned to the NVIDIA stack, `roster.json` rebuilt from the live registry. Verify with `check_roster.py` (0 errors) and by printing a wrapper chain — the coder chain must contain only NVIDIA pairs.
- **Role differentiation**: distinguish roles with prompts, skills, tools, timeout, and budget. Do not hide alternate remote models in wrapper arguments, fallback pools, roster checkers, or live cron pins.
- **Local judge**: Laya is a local decision component, not a remote fallback. Keep the bridge cold-path-capable; a warm service may be installed but must remain disabled unless the owner explicitly enables it.
- **Single source of truth**: keep the repository registry, wrappers, allowlists, roster snapshot, live Hermes config, live cron pins, the session compressor (`compression.compressor_model`), and MoA presets on the same pair.

Before changing policy or adding the local judge, follow `references/model-routing-and-local-judge.md`.

## Slot scheduling, budgets and timeouts (always-on)

These rules decide whether the pipeline runs at all. Apply them to every slot you add or retune.

- **Budget must fit the window with headroom.** Keep a slot's budget at least ~300s below the
  job's script timeout. After the model returns, the slot still owes report writing, commit and
  delivery; a budget that reaches the timeout guarantees the scheduler kills the slot *after* the
  work, leaving the changes uncommitted and the slot reporting nothing.
- **Sum the budgets that share an hour.** All budgets scheduled inside one hour (coders + cloud
  roles + triggered roles) must fit inside 3600s. The model lock turns an oversubscribed hour into
  deadline failures for whoever waits — the role fails with no deliverable while the lock is busy.
- **One heavy agent at a time: rotate, don't parallelize.** With four coder slots use
  `M 0-23/4`, `M 1-23/4`, `M 2-23/4`, `M 3-23/4` so exactly one coder starts per hour and every
  project comes back every 4 hours. Same pattern for cloud roles: give each its own minute window
  (`:07`, `:13`, `:37`, `:43`, `:49`) instead of stacking them.
- **Enforce the model timeout yourself.** `subprocess.run(..., capture_output=True)` kills only the
  direct child; the agent's grandchildren inherit the stdout pipe, so `communicate()` blocks until
  they exit and the slot outlives its own budget. Run the child in a separate session, kill the
  whole process group with SIGKILL on timeout, and write output to temp files instead of pipes.
  Probe: `scripts/test_timeout_group.py`.
- **A timeout without a deliverable is not a failed slot.** If the timed-out attempt wrote nothing
  to disk, no side effects happened, so the next model in the chain may be tried safely. Split the
  slot budget across the chain (first attempt ≈60%, remainder to the fallback) so a hanging primary
  cannot starve the backup.
- **Adding a model to the allowlist can take down every role.** The engine asserts at import that
  the allowlist and its dead-model list are disjoint; adding a verified model while it is still
  listed as dead fires that assert and kills all wrapper roles at once. Verify the model live,
  then remove it from the dead list in the same change.
- **Cron scripts are files, not commands.** `hermes cron create --script` accepts a filename
  relative to the profile's scripts directory (not a command, not an absolute path). Put a small
  shell runner there and point the job at it.
- **Generation roles (artist/musician) execute only in the night window, never on demand.**
  The window (default 03:00–09:00) comes from `NIGHT_START`/`NIGHT_END` env read by the entry
  script; set it in the tracked wrapper — the runtime copy under `~/.hermes/scripts/` is
  gitignored, so an entry-script default alone is invisible in git. Daytime wrappers only enqueue
  into `queue/<role>/`; night wrappers (`--force`) drain. External generation hubs follow the
  same shape: one submit-window cron, one collect cron (`communication/peer-agent-hub`).
- **No per-minute polling crons.** A health check every minute is the load it pretends to detect;
  merge health/telemetry into one maintenance job at most every few hours. A job the owner paused
  by hand stays paused until its cause is fixed — see `devops/agent-swarm-cron-operations`,
  "Scheduling hygiene for resource-bound roles and owner-paused jobs".

## Self-HPO cycle (H-step / P-step)

The harness (`jobs.json`, role prompts, skills, model pins) and the agent policy (what each role does per run) are separate layers and evolve on different loops:

- **H-step (harness optimization):** one role — `LV-harness-opt` (formerly `LV-supervisor`) — reviews attempt logs, `check_roster` results, and `l3_critic` verdicts once per day (hour `:45`). It rewrites `jobs.json` and role prompts to fix recurring failures (rc=75, stale, timeout chains). Output: `reports/harness-opt-*.md` + commit in `orchestration/jobs/jobs.json`.
- **P-step (execution):** every coder/artist/musician/producer runs by the current prompt; result is recorded in its off-report; the next slot reads the previous off-report and corrects.
- **Gate:** the cycle is successful only when — per 24h — 0 new `stale/unresponsive`, all 4 project cron jobs green, and ≥1 release artifact produced.
- **Owner acceptance for "the protocol works": a real release exists.** Green slots, a filled `STATE.json`, a healthy-looking table and a passing gate are not evidence — the proof is a project folder in `CompleteProjects/` with its dossier, the slot refilled from the queue, and `released_count` grown. Verify by running the chain end-to-end by hand (gate → freeze → machine verdict → `conveyor.py run --apply` → read the release folder back) before reporting the protocol as working.

## A-Evolve: 3-layer protocol evolution

Layer 1 — Task-harness: `orchestration/jobs/jobs.json`, `~/.hermes/config.yaml`, role prompts, `agents/templates/`. Lives in the repo under version control.
Layer 2 — Evolver: `living_code_agent_wrapper.py` + `check_roster.py` + the cron scheduler. Cycle: model call → off-report → check → commit.
Layer 3 — Meta-evolver: `LV-harness-opt` extends into editing `living_code_agent_wrapper.py`, `cycle_close.py`, `l3_critic.py`. Output: PR in `orchestration` + Lord review.

### Freeze gate (deterministic, `scripts/freeze_gate.py`)

The Lord's freeze gates are computed by a script, never by the LLM's own counting:

```bash
python3 scripts/freeze_gate.py ~/LivingCode/ProjectN      # human output, rc 0/1
python3 scripts/freeze_gate.py ~/LivingCode/ProjectN --json
```

- **(a) open defects**: the project's own defect registry is the source of truth — `defect_registry.json` (count entries with `status` not in closed/resolved/fixed) or `DEFECTS.md` (count table rows whose "where closed" cell is empty/`—`). Historical entries about already-fixed defects are **not** open defects. Findings the auditor reports about the live tree surface through the tests gate (c), not through a history grep.
- **(b) open plan items**: unchecked `- [ ]` lines in `PLAN.md`; lines explicitly deferred ("вне скоупа", "deferred") do not block.
- **(c) tests**: `pytest -q` with the project's venv if present, else `~/build/bin/pytest`. `rc=0` pass, `rc=5` (no tests collected) is **not** a failure, `rc=4` is a broken command — report it as a gate-script error, never as a failing suite. No plugin-dependent flags (`--timeout` needs `pytest-timeout`).
- **A gate timeout hides red tests.** `rc=124` means "did not finish", not "not failing": a suite slower than the gate budget can be failing all along. Learn the truth once out-of-band with a bigger budget, then cache the verdict — `freeze_gate.py --run-tests` writes `state/test_verdict/<Project>.json` and the gate reads that cache. The cache is stale when source files changed after the run ⇒ the verdict is unconfirmed ⇒ no freeze, and the report says "no fresh verdict" instead of guessing. Refresh the cache in the coder's slot, not the Lord's — a heavy suite does not fit the Lord's slot budget.
- **(d) Laya triage** is advisory and does not override the formal verdict.
- The Lord's verdict in `reports/lord*.md` must equal the script's ИТОГ; the conveyor reads that verdict, so a hand-written "ГОРЯЧИЙ" without a green gate run is a defect.

## l3_critic deterministic gate

Before every coder commit, run `python3 <scripts>/l3_critic.py <deliverable> <criteria>` → verdict `stabilen` / `regress` / `nuzhna_rabota`.
- `stabilen` → commit
- `regress` → do not commit, fix code, re-run check
- `nuzhna_rabota` → note in off-report that rework is needed
This is the cycle-closing gate: a deterministic reconciliation of the agent's numeric claims against machine-readable facts (actual test run, defect registry). Absence of data counts as FAILURE, not success. Never wire a linter or self-report as the cycle gate.

### Owner verification law (standing rule)
After any edit anywhere — config, cron, script, prompt, wrapper — verify the result before declaring the work done: read back the changed file, grep for the old value, run `py_compile` on Python files, and exercise the affected path live. Do not claim a result; prove it. Undetected empty strings, unclosed quotes, or silent model drift are treated as defects, not completed work.

# VERIFICATION CONTRACT — MAIN LAW (added 2026-11-08)
**Core principle**: "NE SAY WHAT YOU CANNOT PROVE"
- "должно заработать" ≠ "заработает" — без 100% доказательства не надо хвастаться$result потому что это обман
- Обман недоопустим. Не сумел — прямо скажи: "Не смог!"
- Every assertion must be pre-proven by code execution and analysis of results
- This contract replaces the old nemotron blanket ban — proof, not prohibition, is the safeguard
- Embedded in `living_code_agent_wrapper.py` as `VERIFICATION_CONTRACT` constant
- Applied at wrapper level: before reporting any result, verify it can be demonstrated via code execution

## Auto-release

When the Lord (`LV-lord-of-code`) issues verdict `ГОРЯЧИЙ` for a project and `l3_critic` returns `stabilen`, `LV-producer` automatically:
1. Tags the commit `vX.Y.Z`
2. Copies APKs to `~/apkexport/` as `<project>-vX.Y.Z-<имя>.apk`
3. Writes `reports/release-<project>-vX.Y.Z.md`
4. Pushes the tag

No human confirmation is needed. If verdict is not `ГОРЯЧИЙ` or `l3_critic` is not `stabilen`, the release is skipped and the off-report states why.

## Telegram delivery from role prompts

Report delivery is owned by the ENGINE, not by the role: the role writes an MD file and hands it over; `living_code_agent_wrapper.py` → `deliver_role_digest()` sends exactly ONE document via the Cathedral Bot API (`sendDocument`, `chat_id=-1004431090317`, `message_thread_id=252`, token read at runtime from `~/.hermes/secrets/cathedral_bot_token`). Role prompts must say «Отчёт НЕ отправляй сам» — a self-sending role produces two documents per run.

The direct `curl` + Bot API path remains valid only for scripts that do NOT go through the wrapper (e.g. `supervisor_cron.py`) and as a 429 fallback between bots: `curl -s -X POST "https://api.telegram.org/bot<TOKEN>/sendDocument" -F chat_id=-1004431090317 -F message_thread_id=252 -F caption="Отчёт <role>" -F document="@/home/thomas/LivingCode/reports/<file>.md"`. Never `hermes send`.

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

### Protocol-Wide Model Switch

1. Confirm the candidate pair with a live request that checks HTTP status, non-empty content, tool-call behavior when required, and any capability the protocol depends on.
2. Work from an isolated worktree when the primary checkout contains unrelated edits. Stage and commit only files changed for the switch.
3. Write invariant tests first: every active routing layer must resolve to exactly the approved pair, and wrappers must not carry hidden model arguments.
4. Update the engine allowlist/fallback pool, roster checker, repository cron registry, wrapper invocations, roster snapshot, Hermes config, fallback list, compressor model, MoA presets, and live cron pins as one change.
5. **Retire the old model everywhere.** Grep the entire repo, `~/.hermes/`, and all wrapper/prompt/script files for the old model id. Zero matches must remain in active routing layers (historical entries in `detail`/`last_error` logs are archival, not active).
   - Full purge (owner demand: "the model must not exist anywhere") additionally covers: `agent.reasoning_overrides.<id>` and `providers.<p>.models.<id>` in the Hermes config (CLI-only: `hermes -p default config unset "providers.<p>.models.<id>"` — direct file writes are refused by a guard, and the exact nested path must be discovered by walking the YAML, not guessed); role prompt text in the live registry (`hermes -p default cron edit <id> --prompt "<text>"` — the model name often lives in prose, not in routing fields); quota-state JSON; inference-receipt logs; skill prose in the active profile and its `skills-export/` copy; the repo's `hermes-config/config.yaml` copy; and the `orchestration/jobs/jobs.json` mirror, which must be re-copied from the live registry after any registry edit.
   - Another profile's skills/cron/memories are out of scope without an explicit owner instruction: report them as leftovers instead of editing them.
6. If a decision utility depended on a capability the new remote model lacks, preserve its public contract and adapt the backend to the local judge. Never fabricate capability data.
7. Merge the repository change before switching live routing; a worktree edit does not affect the live symlinked runtime.
8. Verify by reading back config, fallback, and cron state, then exercise a real role, a tool call, and the local-judge cold path.

### Model access and bans — read the engine, not this prose

- The engine owns `BANNED_MODEL_SUBSTRINGS` and a `HISTORICALLY_DEAD` list, and both are enforced
  at import time. Read their current values from `scripts/living_code_agent_wrapper.py` before
  assuming a model is reachable or forbidden — prose about access goes stale.
- A model can be available at the provider and still be refused by the engine. Prove access with a
  live request (non-empty answer, expected tool behaviour), then add it to the allowlist **and**
  remove it from the dead list in the same change — otherwise the import-time assert kills every
  wrapper role at once.
- The owner's standing ban on the nemotron family is a mandate, not a temporary flag: any role,
  wrapper, allowlist or registry entry passing nemotron is a defect to remove.
- Under the VERIFICATION CONTRACT the safeguard is proof, not prohibition: a model that cannot
  demonstrate its results must say so instead of producing plausible output.

Detailed layer map, test shapes, and verification commands: `references/model-routing-and-local-judge.md`.

## Monitoring and Telemetry

The `living-code-supervisor` job runs at T+95min and:
- Queries all cron jobs via `hermes cron list`
- Analyzes success/failure/never-run status for the previous cycle
- Generates a Markdown report with a Mermaid Gantt chart visualizing job timings and statuses
- Sends the report as a media attachment to Telegram (to avoid spam filters)
- Optionally exits with error code if any critical jobs failed, alerting the user

## Professor/Searcher Knowledge Pipeline

Searcher → Professor flow is file-based: Vault Учебник.md → `knowledge-base/` → `journal.md`.
No broadcast to running sessions.

| Agent | Behavior |
|-------|----------|
| **Searcher** (LV-searcher) | Finds AI/code trends, writes topics with 🔴 markers into the Vault textbook |
| **Professor** (LV-professor) | Studies the 🔴 topics, flips them to 🟢, writes into `knowledge-base/` |

Both are cloud roles: give each its own minute window and budget so they never collide (see
"Slot scheduling, budgets and timeouts"). Read their live schedule from the registry
(`hermes cron list`) — schedules get retuned, do not copy numbers into this skill.

**Knowledge sources**: `/home/thomas/Documents/ObsidianVault/Учебник.md` is the single source of
truth; `GodModeCoder/Учебник.md` and `LivingCode/textbook/` are deprecated.

## Pitfalls and Troubleshooting

- **Partial model switch**: Changing only the engine allowlist leaves live cron pins, wrapper arguments, roster gates, or Hermes fallback entries on another model. Inventory all routing layers before editing and assert the invariant across them.
- **Grep false positives**: Repository-wide model searches include documentation, historical maps, and dead-model registries. Classify each hit as active routing, archival history, or prose before treating it as a defect.
- **Read-only inspection**: Prefer `read_file`/`search_files` over terminal scripts for inspection — terminal commands can each gate on the owner's approval, and large output (cron lists, job transcripts, diffs) truncates; redirect anything big to a scratch file and read it back. Never start a search pattern with a dash: it is passed to ripgrep as a flag — escape it (`\-\-model`) or match the bare token.
- **Approval batching**: Each terminal command can cost one owner approval — run multi-job live switches (N × `hermes cron edit`, config sets) as one shell-loop script. An approval-timeout block is a hard stop: ask, never retry and never reach the same outcome by another path.
- **Duplicate fallback retry**: A one-model policy must not put the same pair into the engine twice; deduplicate the chain and let a failed attempt terminate cleanly.
- **Chain order is not evidence of order.** Print the effective chain by running one wrapper with `PYTHONUNBUFFERED=1` and grepping its chain line: Python block-buffers stdout when it is piped, so without that variable the chain line never reaches captured output and you end up "verifying" a stale chain from a log file.
- **pytest exit codes are not interchangeable.** `1` = tests failed, `5` = no tests collected, `4` = usage error (for example an unknown option such as `--timeout` when `pytest-timeout` is not installed). Report rc=4 as a broken gate script, not as a failing suite, and never add a plugin-dependent flag to a gate script without checking that the plugin exists.
- **A green `freeze_gate.py` is NOT release readiness.** The gate checks only three things (open registry defects, open PLAN.md checkboxes, pytest rc) — it never checks the conveyor's 100%-cold-code criterion. `scripts/conveyor.py` (`cold_status()`, ~line 140) independently counts a source file as HOT when its first line is `# HOT` OR when it has no marker and was modified within `HOT_WINDOW` (48 h), and refuses to release while `hot > 0`. So a slot can pass the gate and still be blocked by the conveyor. Check both: `freeze_gate.py <slot>` for the formal verdict and `conveyor.cold_status(<slot>)` for the release criterion.
- **The hot/cold marker system can be dead code and still look configured.** `marker_guard.SAFE_SUFFIXES` originally listed only `.md/.rst/.txt` — no source file was ever marked, so the conveyor's "100% cold" criterion was unreachable for any actively developed project. When a release looks impossible, check which suffixes the marker guard actually allows (it must cover the project's code languages; keep `#`-comment languages only, and keep rejecting shebang/binary files).
- **A freeze must freeze, not wait for the file to age out.** The old rule marked a file COLD only when it was older than 48 h — the coder edits every cycle, so nothing ever became COLD and no release was possible. Freeze semantics: after the gate passes, mark every marker-safe file COLD and write a freeze stamp (`state/freeze/<project>.json` with `frozen_at`); afterwards a file counts as HOT only if its marker is `# HOT` or its mtime is newer than the stamp. The stamp and the markers must be written in that order, otherwise the marker writes look like post-freeze edits.
- **A cron job parked in the far future never fires.** `LV-lord-of-code` and `LV-producer` were registered as `once` at 2099-01-01 — the release chain had no trigger at all, and nothing in the logs showed it because "never scheduled" looks like "nothing to report". After changing any stage's schedule, read it back from the registry (`hermes cron list` / the job's `schedule` field) and confirm the expression is a recurring cron.
- **Decide the verdict in a script, not in prose.** The Lord's LLM could write "ГОРЯЧИЙ" regardless of the gate; the conveyor then trusted the prose. Write a machine verdict (`state/verdicts/<project>.json`) from the deterministic gate and have the conveyor read that file first, falling back to prose only when no machine verdict exists. Keep the report prose in sync, never as the source of truth. Run the deterministic script **before** the LLM inside the role's wrapper: the model then narrates a decision it cannot overturn, and the machine verdict file is always the newest artefact.
- **`STATE.json` `hot_files` means dirty git files, not `# HOT` markers.** `generate_state._hot_files()` counts lines of `git status --porcelain`; the `# HOT`/`# COLD` marker semantics live only in `conveyor.cold_status()` and `cycle_close.hot_files()`. Do not read `hot_files: 0` as "100% cold code" — the two metrics are unrelated, and a stale `STATE.json` can claim `ready_for_publish: true` while the working tree is dirty. Recompute both before asserting readiness.
- **A shared reports directory mis-attributes results.** All roles write into one `reports/` folder and slots run concurrently, so "the newest report file" is often a neighbour slot's report — the measurement then credits another role's output to this run. Resolve the report by role prefix (`_pick_agent_report(prefix, since)`) or by an explicit path (pilot runs), never by mtime alone.
- **A verification slot must start its long suite first, not last.** A typical project suite runs 20–25 minutes while a verification role's slot is 900 s, so a foreground run inside the slot always truncates and the report then grades a tree it never saw. Launch it as a tracked background job first — on the Hermes CLI the runtime refuses shell-level `nohup ... &` inside a foreground terminal call, and a job launched via `terminal(..., background=True, notify=True)` reports through the job capture, NOT through the scratch file you redirect, so never plan to tail a log the job never writes. While it runs, gather the other gates, then read the verdict from the `N passed ... in T s` line (on a fast suite a final foreground re-run gives the receipt directly). rc=124 means "did not finish", never "red" — and never publish a percentage derived from a truncated run; say "verdict not confirmed" instead.
- **Count plan checkboxes in every format the plan uses.** Living Code plans carry both `N. [x]` (numbered phases) and `- [x]` (sub-items); grepping only the dash form undercounts by an order of magnitude and turns a fully closed plan into a low readiness score. Count both patterns and sum them.
- **Scope defect and `[СР]` counts to the live tree and to open entries only.** A raw recursive grep over the project directory sweeps in archived reports, `.bak` copies and already-closed remarks, so the count balloons and the slot reports a blocker that does not exist. Exclude report/backup directories and count only entries that are not marked closed.
- **A stale test-verdict cache is a finding, not a verdict.** `state/test_verdict/<Project>.json` is valid only while no source file changed after its `source_mtime`; once the tree moved, the cached rc describes an older tree. Compare `git log -1 --format=%ct` with `source_mtime` before quoting it, and refresh it with `freeze_gate.py --run-tests` outside the verification slot.
- **Concurrent slots of the same role can publish contradicting verdicts.** When a parallel slot has already written a readiness number for the project, do not edit that line (the journal is append-only and other roles write concurrently) — append an explicit correction line stating which run and which numbers changed it.
- **A pilot that runs inside the live pipeline changes the system it measures.** Run a controlled comparison with the next-stage trigger disabled (`next_job_id=None`) and delivery off (unset `LIVING_CODE_TELEGRAM`), tag those records `pilot: true`, and keep pilot and live runs in separate statistics — otherwise the pilot both perturbs the protocol and contaminates the ranking it is meant to produce.
- **Free-tier models fail in the agent loop, not in the code.** Probe of 5 Nous `:free` models (23.11.2026, `state/free_capability.json`): 4 wrote a correct implementation that passed pytest in 17–25 s, but 2 of them then hung in the agentic loop until the timeout (one produced the file, one produced nothing). Conclusion: the free tier is fine for bounded tasks ("write this file and stop"), digest/metrics and shadow sampling, and worthless for long multi-step work — cap its attempt (~240 s) and never give it a role that must drive a long loop. Measure capability before assuming a tier is useless; the first verdict here was wrong because the verifier itself was broken (module-level asserts are not collected by pytest — wrap them in `def test_...`).
- **An external model audit is evidence, not authority.** Audits from top-model web tiers (Gemini/Claude/Grok, daily free quotas) enter the evolution as findings mapped to graph nodes and mutations; they never write a release verdict — only the deterministic gate may release. Keep the audit input bounded and collect answers asynchronously: a free tier may need a second pass hours later, so never block a slot on it.
  - **Choose the transport by the provider's link-following ability, not by preference.** Measured: Grok opens a public repo URL and reads the files itself; the Gemini and Claude web tiers do not follow GitHub/raw links and ask for the text instead. For a link-following auditor publish an auditor-facing mirror (one blind commit + `AUDIT_REQUEST.md` in the root) and send the URL; for the others ship an inline text bundle chunked at ~110 KB, one chat per chunk.
  - **Re-verify every P0/P1 against the live tree before acting on it** — line accuracy differs sharply between tiers, and a wrong `file:line` is worse than no reference.
  - **Lift the session cookie by cookie.** A cookie file passed in bulk silently stores a single bogus cookie, so the page stays logged out while every command reports success.
  - **The audit is a registered stage; what blocks is the gate, not the slot.** The auditor role runs in its own `no_agent` cron window, parallel to the project slots — a project slot is never blocked on a free tier's second pass. The release path fails closed instead: a machine-verified confirmed P0 (and, under the strict gate, a missing or stale audit) blocks the release, and the verdict always comes from the deterministic gate, never from the auditor's prose.
  - **Findings live in a registry, and only an explicit `resolved` closes them.** Confirmed findings become open defects in the defect registry and graph nodes; a defect closes when the auditor marks it resolved, never because a later audit stopped mentioning it. A missing finding means "not seen", and an empty audit must neither close defects nor pass the gate.
  Procedure: `references/external-audit-tiers.md`; the built-in cycle, verifier semantics and browser runbook live in the `devops/cloud-audit-loop` skill.
- **A role's model must fit its slot budget.** Measure the model's real duration per role before fixing the scheme: a 669 s auditor inside a 900 s slot leaves no room for report writing and delivery. Score roles by quality *and* by time-in-slot, and reserve the slow models for roles with a matching budget. The scorer must carry the role→window map itself: a model whose measured duration exceeds the role's window (minus a headroom for report, commit and delivery) is not a candidate, a model whose every measured run failed is a measurement of failure rather than a candidate, and a role with no fitting candidate gets **no** scheme entry instead of the least-bad model that will be killed at the slot timeout. Numbers and the measured fit table: `references/role-model-rotation.md`.
- **A failed run leaves no trace in the measurement log.** Write the measurement record on EVERY exit path — success, non-zero rc, invalid receipt, timeout. If only the success path records, the models that fail are exactly the ones missing from the comparison table, and the ranking silently rewards whoever happened to finish. A model absent from the table is a measurement gap, never evidence of good behaviour.
- **A timeout in a model comparison means "did not fit the budget", not "bad model".** The engine caps the first attempt at ~60% of the remaining slot budget while fallback models remain, so a 1500 s pilot gives model #1 only ~863 s. Re-measure slow models with a larger budget before ranking them and report both facts (fits-in-slot vs quality).
- **A gate that counts historical records can never pass.** If the release gate counts every entry of a project's own defect registry as a fresh finding, every project stays blocked forever and the conveyor never ships. Scope the count to the registry's *open* entries (status `open` / empty closure cell) — historical rows about fixed defects must not block. Implemented as `scripts/freeze_gate.py` (2026-11-22): the Lord's prompt calls the script and may not recount by hand; the verdict it prints is the verdict.
- **Capability regression**: `logprobs` and similar provider features are not interchangeable with a plain confidence value. Keep the decision utility's CLI stable and move the verdict to the local judge rather than silently changing its semantics.
- **Optional warm service becomes mandatory**: Installation may provide a warm unit, but the bridge must still work when the service is stopped and the unit must not be enabled by default.
- **Unrelated dirty worktree**: Never stash, reset, stage, or commit foreign edits. Use a dedicated worktree and explicit file paths. The live runtime is the primary checkout behind the `~/.hermes/scripts` symlink — deploy into it after committing, and when a dirty primary file overlaps your branch edit, three-way merge that file by hand (`git merge-file`: primary working copy as ours, merge-base blob as base, branch blob as theirs) instead of stashing.
- **Model drift errors**: Inspect the job's effective route with `hermes cron list`. Clear or update legacy snapshots only when current Hermes source or the CLI confirms they affect routing.
- **SSH/permission errors**: Jobs that interact with Git (e.g., vault_git_sync) require valid SSH keys loaded into the agent. Ensure `ssh-add` has been run for the relevant key.
- **Path issues**: All paths should be resolved via the unified path resolver (`/home/thomas/.hermes/scripts/paths.py`). Avoid hardcoded Windows or absolute paths.
- **Overlapping heavy agents**: Ensure only one long-running reasoning stage runs at a time; the sequence above guarantees this. If you adjust timings, verify no overlap.
- **Flash drive not found**: The backup-skills-to-flash job expects a flash drive mounted at a specific location; update the script if your mount point differs.
- **Conveyor edge cases**: An empty queue leaves the freed slot empty until the queue is refilled; several ready slots are processed sequentially; a slot without STATE.json is skipped with a reason, never released on assumption. Release criteria are conjunctive — see `references/conveyor-system.md`.
- **Script robustness**: Always check for executable existence before invoking them in scripts (e.g., `if [ -x "/path/to/python" ]; then ...`). Provide fallbacks to system executables when virtual environment paths may not exist. Use `command -v` or `[ -x "$path" ]` checks to prevent hard failures.
- **Assuming model ban persists**: Check the engine's current `BANNED_MODEL_SUBSTRINGS` and `HISTORICALLY_DEAD` values before deciding whether a model may run — both are enforced at import, and the allowlist/dead-list assert kills every wrapper role at once when they disagree.
- **`agents/journal.md` is binary to grep — always grep with `-a`.** The file contains NUL bytes, so a plain `grep -n 'MARKER' journal.md` answers only "binary file matches" and no line numbers: every anchor scan, trigger check and verdict lookup silently returns nothing and looks like an empty journal. Use `grep -an '\[TRIGGER_AUDITOR\]' agents/journal.md | tail` (and `grep -an` for `TRIGGER_LORD`/`AUDIT_RETURN`) when locating the live trigger and the last verdict.
- **`pgrep -f` matches your own shell.** The pattern appears in your own command line, so `pgrep -f 'pytest -q'` reports RUNNING for the shell that is checking, and a finished background suite looks alive. Poll by PID (`ps -p <pid> -o pid,etime,stat`) or bracket the pattern (`pytes[t]`) so the checker cannot match itself.
- **A live trigger means: last anchor has no auditor verdict after it.** Scan for the last anchor with an ANCHORED pattern (`grep -an '^\[TRIGGER_AUDITOR\]' ...`) — prose lines inside other roles' entries quote markers and pollute a loose grep — then match the project name in the verdict (`[AUDIT_RETURN]`/`[TRIGGER_LORD] <same project>`) against the anchor's project: a verdict for another project that merely sits after the anchor does not close it. 0 verdicts for that project = the trigger is alive. Concurrent slots rewrite the journal during your slot, so line numbers captured early go stale — re-scan for the last anchor and for verdicts immediately before appending yours. Do not re-audit a project whose trigger already has a verdict.
- **Route findings by Laya's `action`, not by your own severity feeling.** `chinit_seychas` → [AUDIT_RETURN]; `otlozhit` → plan/next slot; `operatoru` → the owner. A finding with kategoriya `kritichno` but action `otlozhit` (secrets in git history, key rotation) is NOT a reason to block the chain: the coder cannot rotate the owner's keys or rewrite history, so the verdict stays [TRIGGER_LORD] and the finding goes to the operator. Weighing your own judgement over the triage breaks the chain's speed contract.
- **An audit slot must finish its own receipt ledger.** Count artifacts_checked as real executed commands (tests, greps, commits read, triages, journal append) and attach a receipt per item with the command and its output; a report without receipts is rejected by the Evidence Gate. Keep the report to the one prescribed filename — extra copies pollute the shared reports directory and mis-attribute results to other roles.
- **Classify secret hits with strict value-shaped patterns first.** Word-shaped regexes (`token`, `secret`, any 32-hex run) return mostly noise in Living Code trees — brand colour TOKENS, env-var names, docs — so a raw hit count reads as a leak that is not there. Scan tracked non-test files for value shapes (`AKIA[0-9A-Z]{16}`, `ghp_/gho_`, `sk-`, `xox[baprs]-`, `-----BEGIN`, `PRIVATE KEY`, quoted credential assignments) and report the broad scan as classified noise, never as findings.

## Repository Publication with Localization

Publish a Living Code Protocol repository on GitHub with full three-language documentation (Russian, English, Spanish), Grok illustration prompts, and all phase reports.

### Trigger
Use when the protocol documentation, reports, and prompts are ready for public repository publication and the user wants a clean, localized repo without references from other sessions.

### Procedure
Follow `references/repo-publication.md` for the full step-by-step procedure: cross-session contamination audit, three-language docs, Grok illustrations folder, `.gitignore` setup, remote verification, README-driven file placement, staging protocol files (including nested `orchestration/` git workaround), README-vs-repo verification, and push.

### Pitfalls
- **Nested git repo**: `orchestration/` has its own `.git`. `git add orchestration/` creates a gitlink, not the files. Either `git rm --cached orchestration` and add individual scripts, or use `git submodule add`.
- **README mismatch**: adding files to root when README puts them in `orchestration/scripts/` or `orchestration/bin/` creates a repo that doesn't match its documentation. Always align file placement with README.md before staging.
- **Force-push to wrong remote**: always verify `git remote -v` and `git log --oneline origin/main -1` after fetch before pushing.
- **Corrupted remote ref**: if `git fetch` fails with `bad object refs/remotes/origin/main.bak.bak.bak`, delete the broken ref file directly from `.git/refs/remotes/origin/`.
- **Missing language variant**: publishing RU but not EN/ES breaks the localization contract. All three READMEs and all three docs files must exist together.
- **gitignore blocks protocol files**: some protocol scripts may match `.gitignore` patterns. Use `git add -f` to force-add them when they belong to the protocol repo.
- **GitHub Push Protection blocks a history that ever contained secrets** (`GH013`) — force-push won't help; publish a squashed snapshot of the current tree without the secret-bearing dirs and verify with `git ls-remote`. Recipe: `references/repo-publication.md`.

## References

See `references/model-routing-and-local-judge.md` for the system-wide model-switch workflow, routing-layer map, invariant-test shapes, live switch procedure, fallback-chain construction rules, release-gate determinism rules, and local-judge integration contract.
The producer-slot readiness recipe — counting plan checkboxes in both formats, running the long suite in the background, scoping `[СР]` and HOT counts to the live tree, appending a correction line when a parallel slot published a contradicting verdict — lives in the `living-code-supervisor` skill, file `producer-readiness-grading.md` under its `references/` directory.
See `references/conveyor-system.md` for the conveyor scheme (queue = `Projects/`, working slots = `Project1..4`, releases = `CompleteProjects/`, release criteria, largest-project-first refill, commands, end-to-end test).
See `references/repo-publication.md` for the full Living Code Protocol repository publication procedure.
See `references/role-model-rotation.md` for the role→model rotation experiment: `rotation.json` schema, engine resolution, measurement records, controlled pilot recipe, and how the measured scheme is frozen in.
See `references/external-audit-tiers.md` for using free top-model web tiers (Gemini/Claude/Grok) as external auditors of the protocol tree: artefacts, session requirement, procedure and pitfalls.
See the `devops/cloud-audit-loop` skill for the external-audit stage as built into the protocol: the closing cycle (snapshot → auditor → verify → defect registry → gate), the verifier's severity semantics, the bundle builder and the browser runbook.

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/promote.py` | Core promotion logic - callable manually: `python promote.py project-name` |
| `scripts/promote_check.py` | Cron wrapper - exit 0 if promoted, 1 if none, 2 on error |
| `scripts/generate_state.py` | Generates STATE.json from PLAN.md + evolution summaries + file mtimes |
| `scripts/cycle_start.py` | Full cycle start with Phase 0 promotion check |
| `scripts/model_purge_sweep.sh` | Purge-check: counts a model id across every routing/config/prompt/quota/log/skill layer and prints per-layer hits; exit 1 if any active layer still matches (`bash model_purge_sweep.sh <model-id>`) |
| `scripts/test_timeout_group.py` | Probe: proves the model-call timeout really stops the call (SIGKILL to the process group) instead of blocking on inherited pipes |
| `scripts/freeze_gate.py` | Deterministic freeze gate for a working slot: open defects from the project's own registry (JSON `status` / markdown closure column), open PLAN.md items, pytest verdict (rc=0/5 pass, rc=4 broken command, rc=124 timeout → use the cached verdict), Laya triage, final ИТОГ; rc 0 = freeze allowed. `--run-tests` refreshes `state/test_verdict/<Project>.json` |
| `scripts/role_score.py` | Scores measured role×model runs from `state/role_runs.jsonl` (success rate, duration, artifacts_checked, verdict/receipt presence, findings depth) and recommends the best model per role; slot-fit aware — it excludes models that miss the role's window and models whose every run failed, and leaves a role with no fitting candidate without a scheme; `--apply` writes the recommendation into `rotation.json.scheme`, `--pilot-only`/`--live-only` separate controlled runs from live ones |

| `scripts/cloud_audit.py` | Browser-side driver for external audits of the protocol tree: attaches a zip archive to the provider's file input via CDP, types the audit prompt, waits for the answer, saves markdown |
| `scripts/build_audit_bundle.py` | Packs the protocol code into one text bundle for the external auditors (per-file headers, literal secrets redacted in place, oversized files skipped) |
| `scripts/cloud_audit_session.py` | Browser session driver for the audit stage: lifts the Google session from the Hermes partition, uploads the bundle, types the prompt, saves the answer to the report file |
| `scripts/external_audit_gate.py` | `mirror` / `verify` / `gate`: builds the auditor-facing snapshot, verifies `file:line` findings against the live tree, fails closed on a confirmed P0 or an empty/stale audit |
| `scripts/audit_cycle.py` | The audit stage: `refresh` (bundle → auditor → verify → defect registry → verdict) and `check` (freshness + P0, offline, rc 0/1/2) |
| `scripts/audit_defects.py` | Keeps the defect registry and mirrors open defects into the knowledge graph; closes a defect only on an explicit `resolved` |
| `prompts/cloud_audit_prompt.md` | Audit brief for external top-model auditors: security, correctness, dead/unbuilt/broken, gate-bypass surface, role map, P0/P1/P2 table with file:line |

The live conveyor implementation lives in the protocol repo as `scripts/conveyor.py`
(queue → working slots → releases, largest-project-first refill); its behaviour and commands are
documented in `references/conveyor-system.md`.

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
