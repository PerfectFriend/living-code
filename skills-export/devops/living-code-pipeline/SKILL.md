---
name: living-code-pipeline
description: Manage Living Code 4‑hour pipeline for GodModeCoder.
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [living-code, pipeline, cron, supervisor, model-assignment, conveyor, queue, promotion]
    related_skills: [godmode-coder, super-coder, test-driven-development, systematic-debugging, obsidian-graph-engineering]
---

# Living Code Pipeline Skill

This skill encapsulates the 4-hour cyclical workflow that drives the GodModeCoder ecosystem, including evolution of projects, monitoring, deployment, and backup. It defines the sequence of cron jobs, model assignments, and monitoring responsibilities to ensure only one heavy reasoning agent runs at a time, preventing overload and model drift errors.

## Trigger
Use when you need to:
- Understand the sequence and timing of Living Code cron jobs
- Adjust which LLM model is used for a specific job
- Troubleshoot failures in the pipeline (e.g., model drift, sync issues)
- Add or remove a stage in the pipeline
- Review the monitoring and telemetry provided by the living-code-supervisor

## Pipeline Overview (4-hour cycle)

The pipeline executes in a strict sequence with only one heavy reasoning agent (super model) active at a time. Lightweight tasks (no_agent or lightning model) can run in parallel.

| Time in Cycle | Job/Stage | Description | Model Used |
|---------------|-----------|-------------|------------|
| T+0min        | **LV-cycle-start** | Cycle start: promotion check, git sync, health checks, chronicle, briefing | Lightning Model |
| T+0-60min     | live-code-coder-sequence | Runs ONE coder project for ~1h (10 subcycles). Projects rotate: superguard → elemental-life → cybertarot → elemental-life-2. | Super Model |
| T+10-50min    | living-code-encrypted-comm | Encrypted Comm round-robin every 10min (5 agents share state). | Lightning Model |
| T+55min       | living-code-professor-sync | Parallel sync to 4 projects. | Super Model |
| T+55min       | living-code-textbook-learning | Professor studies one topic, deep research, saves to KnowledgeBase. | Super Model |
| T+60-70min    | living-code-filter-overlord | Scans session folders, classifies components (FROZEN/READY/ARCHIVED). Triggered by coder completion. | Lightning Model |
| T+75min       | living-code-banner-deploy | Deploys banners for READY components (after Filter Overlord). | Super Model |
| T+80min       | living-code-dj-studio | Generates audio/music for READY game components. | Super Model |
| T+85min       | living-code-holy-deploy | Final builds: Android, iOS, Desktop, Telegram Bot. | Lightning Model |
| T+90min       | living-code-flash-backup | Backup skills, GodModeCoder, vault to flash drive and create git bundles. | Lightning Model |
| T+95min       | living-code-supervisor | Analyzes telemetry, tunes protocol, generates reports and diagrams. | Lightning Model |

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
| **10 * * * *** | **LV-promote-check** | Hourly check: if any active project has `completion_pct >= 100` and `hot_files == 0` in STATE.json → promote to CompleteProjects, pull next from QUEUE.json | Lightning Model (no_agent) |
| **0 */4 * * *** | **LV-cycle-start** | 4-hour cycle start: promotion check (Phase 0), git pull all repos, Tailscale mesh, model registry, chronicle, encrypted_comm briefing | Lightning Model (no_agent) |

**Conveyor Logic:**
1. Coder completes project → updates STATE.json (`completion_pct=100`, `hot_files=0`, `ready_for_publish=true`)
2. LV-promote-check (hourly :10) or LV-cycle-start (4-hour :00) detects readiness
3. Project moved: `LivingCode/Projects/X` → `CompleteProjects/X_YYYYMMDD_HHMMSS`
4. Next project pulled from `QUEUE.json` (priority order) → copied from `Backup/Projects/` or git cloned
5. New project gets `STATE.json` (0% complete) + empty `PLAN.md` → added to `active` list
6. Event logged to `agents/journal.md` with structured `[PROMOTION EVENT]` marker

## Model Assignments

- **Super Model** (`nvidia/nemotron-3-super-120b-a12b`): Used for heavy reasoning tasks requiring deeper understanding: code evolution, professor sync, textbook learning, creative deployment (banner, dj).
- **Lightning Model** (`nvidia/nemotron-3.5-lightning-30b-a3b`): Used for fast, lightweight tasks: communication, monitoring, backup, supervisor, holy deploy (which is mostly scripting).

The global Hermes config is set to the Lightning model to minimize costs, and individual cron jobs override to the Super model where needed via their job configuration.

## Cron Job Configuration

Each job in the pipeline is configured via `hermes cronjob update` to set the appropriate `model` and `provider`. The snapshots (`model_snapshot`, `provider_snapshot`) are cleared so that the job picks up the current global config on each run, preventing drift_skip errors when the global model changes.

Example command to set a job to the Super model:
```bash
hermes cronjob update <job_id> --model nvidia/nemotron-3-super-120b-a12b --provider nvidia
```

## Monitoring and Telemetry

The `living-code-supervisor` job runs at T+95min and:
- Queries all cron jobs via `hermes cron list`
- Analyzes success/failure/never-run status for the previous cycle
- Generates a Markdown report with a Mermaid Gantt chart visualizing job timings and statuses
- Sends the report as a media attachment to Telegram (to avoid spam filters)
- Optionally exits with error code if any critical jobs failed, alerting the user

## Recent Session Fixes (2026-08-18)

See `references/session-20260818-cron-fixes.md` for detailed fixes:
- **LV-node-health**: Fixed script path, added JSON comment stripping
- **Lord Agent**: Restricted scope to `Projects/*/`, auto-corrects bogus triggers
- **Auditor**: Strengthened prompt for correct `TRIGGER_LORD` project name
- **Duplicate skill**: Removed duplicate `super-coder` in `software-development/`

See `references/session-20260818-professor-fixes.md` for Professor/Searcher knowledge pipeline fixes:
- **Professor Agent**: Now reads from Vault Учебник.md (`/home/thomas/Documents/ObsidianVault/Учебник.md`) as single source of truth
- **Schedule**: Changed from `55 * * * *` to `*/30 * * * *` (every 30 min)
- **Behavior**: Batch process ALL 🔴 topics per run, not just one
- **Result**: All 80+ 🔴 topics studied to 🟢 by 2026-08-18 18:30
- **Duplicate skill**: Removed duplicate `super-coder` in `software-development/`
- **Knowledge consolidation**: Three textbook locations → one Vault Учебник.md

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

- **Model drift errors**: If a job fails with "global inference config drifted since this job was created", ensure the job's `model_snapshot` and `provider_snapshot` are cleared (set to null) so it picks up the current config.
- **SSH/permission errors**: Jobs that interact with Git (e.g., vault_git_sync) require valid SSH keys loaded into the agent. Ensure `ssh-add` has been run for the relevant key.
- **Path issues**: All paths should be resolved via the unified path resolver (`/home/thomas/.hermes/scripts/paths.py`). Avoid hardcoded Windows or absolute paths.
- **Overlapping heavy agents**: Ensure only one Super Model job runs at a time; the sequence above guarantees this. If you adjust timings, verify no overlap.
- **Flash drive not found**: The backup-skills-to-flash job expects a flash drive mounted at a specific location; update the script if your mount point differs.
- **Conveyor edge cases**: If queue is empty when promotion triggers, active slot stays empty until next project added. If multiple projects complete simultaneously, promote_check processes them sequentially in active list order.
- **Script robustness**: Always check for executable existence before invoking them in scripts (e.g., `if [ -x "/path/to/python" ]; then ...`). Provide fallbacks to system executables when virtual environment paths may not exist. Use `command -v` or `[ -x "$path" ]` checks to prevent hard failures.

## References

See `references/pipeline-timing.md` for a detailed table of the pipeline timing and model assignments.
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
hermes cronjob list | grep <job_name>
```

To change a job to use the Super model:
```bash
hermes cronjob update <job_id> --model nvidia/nemotron-3-super-120b-a12b --provider nvidia
```

To run the supervisor manually for testing:
```bash
/home/thomas/.hermes/scripts/wrappers/living-code-supervisor.sh
```