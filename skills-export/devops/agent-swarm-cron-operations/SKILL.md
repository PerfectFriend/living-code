---
name: agent-swarm-cron-operations
description: Operate multi-role agent swarms driven by Hermes cron.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [swarm, cron, multi-agent, orchestration, models, governance]
    related_skills: [hermes-config-backup-restore, living-code-pipeline, godmode-coder]
---

# Operating a multi-role agent swarm on Hermes cron

A swarm is a set of cron jobs where each job is a *role* (coder, auditor, producer, searcher,
…), chained so one role's output starts the next. This skill is the rules for running,
auditing, and reviving such a swarm — not the catalogue of any one swarm's roles.

## When to Use

- Asked to explain, audit, or document what a set of agent cron jobs does as a whole
- Asked to revive, re-plan, or re-model a swarm after it stopped or lost its config
- Adding a role, changing a role's model, or choosing which stages to enable
- A swarm is reported as "running" but its artifacts or state files disagree
- Configuring hand-offs, budgets, or chat delivery for agent jobs

## Audit an existing swarm before changing anything

1. Dump the registry and group by role and schedule; a swarm is usually 15–30 jobs, so read
   them all before deciding anything.
2. Read the failure columns of every job (`last_status`, `last_error`, `failure_streak`, run
   counts). Recurring signatures and what they mean:
   - `Script not found: …/scripts/python /…/entry.py` → the `--script` field holds a command
     string instead of a path. `--script` is relative to `~/.hermes/scripts/`.
   - `403 Authorization failed` / `429 Too Many Requests` → several roles share one model or key.
   - repeated non-zero exit streaks on the cycle-start/keeper role → the chain is dead while the
     roles look individually healthy.
3. Cross-check the *work product* against role counts: if research roles outnumber coder roles
   10:1 in the artifact directory, the swarm is reading instead of building. Report the ratio.
4. Check that claimed state matches reality — parse the state manifest (`STATE.json`-style) and
   compare with git log. Stale `updated_at` next to new commits means the manifest is a
   decoration; say so before trusting any "phase complete" claim from a role.
5. Grep the pipeline scripts for scheduler manipulation (`hermes cron run|pause|resume|edit`,
   `cronjob`), handoffs, and marker writers. Those three greps expose most design problems.

## Rules

1. **One distinct model per heavy role.** Parallel coders sharing a model share its rate limit and
   fail together; give each a different provider model (resolve real ids against the provider
   catalogue, never invent them). Rotate the rest of the swarm onto one cheap default.
2. **Pin every job explicitly**: `model` *and* `provider`, plus `--pin` when the role must keep its
   own model. A job missing either is classed unpinned and skipped silently (`drift_skip`). Verify
   after enabling with `hermes cron runs <job_id>` — the pin must show up in the executed run.
3. **`--no-agent` only for deterministic jobs** (backup, sync, health). Script-only mode discards
   the prompt, so a role marked `--no-agent` does nothing its instruction text describes.
4. **The scheduler is not the swarm's to edit.** A role with permission to "fix cron" will pause
   or rewrite other roles unattended. Roles may only emit proposal files; a human or a dedicated
   approver job applies changes, and the change is recorded.
5. **Chain by events, not by the scheduler.** A handoff that only calls
   `hermes cron run <next_id>` stalls when the id or schedule drifts. Have the finished role write
   an event file (`<agent>.done.<project>.cycle_<n>.json`) consumed by a watcher, keep
   `hermes cron run` as a fallback, and fail loudly when neither fires.
6. **Time-based pulses: one, not four.** Overlapping "pulse" jobs (health every minute, journal ping
   every 10 min, sync every 30, export every 4 h) are four heartbeats for one organism. Merge them
   into a single maintenance job and keep the schedule only where timing is the *reason* for the job
   (backups, nightly GPU-bound creative work). Never schedule a per-minute poller at all: a
   watchdog firing every minute is a load generator, not a watchdog — a node-health job on a
   1-minute cadence once *caused* the node's unhealth it was meant to detect. Health/telemetry
   belongs in one maintenance job at most every few hours; read it on demand between runs.
7. **Budget and back off.** Cap parallel jobs, iteration count, and daily spend per project; retry
   429/403 with backoff and escalate to an incident after N attempts. Unlimited swarms discover
   their provider's limits the expensive way.
8. **Keep the chat channel for exceptions.** Success delivers to a file/local; one digest per cycle
   goes to the chat. `--deliver local --failure-deliver <chat>` makes failures loud and routine
   success quiet.
9. **Bring a revived swarm up in stages**: keeper/backup first, then one project's full chain,
   then the remaining coders, then research and creative roles. Each stage gets a stated pass
   criterion (N clean cycles) before the next one starts.
10. **Enforce model/provider allowlists in the engine, not just the job pins.** A fallback chain
   hard-coded into the wrapper engine is the silent drift source: the first provider error walks the
   chain onto whatever models the chain names, whatever the jobs say they are pinned to. Derive the
   chain from the same allowlist as the pins and refuse (non-zero exit with an explicit message) a
   model/provider outside it — never a quiet substitution.
11. **Size the wrapper timeout to the role's real duration.** A `subprocess.run(timeout=…)` in the
   engine kills the role mid-work (TimeoutExpired lands in `last_error`): the chain burns its whole
   budget and delivers neither report nor trigger. Measure a full role pass once, set the timeout
   above it.
12. **Diagnose slow agents with a no-op probe before touching anything.** A trivial one-word query
    through the exact pinned path (`hermes chat -m … --provider … -q 'ok'`) separates prompt-prefill
    cost from provider latency: minutes with 0 tool calls = the system prompt (skills index) is huge;
    the same delay with a lean toolset = measure the raw provider API before blaming Hermes.
### Scheduling hygiene for resource-bound roles and owner-paused jobs

- **A job the owner paused by hand stays paused** until the misconfiguration that got it paused
  is found, fixed, and verified. Paused-by-owner is a signal, not a glitch — re-enabling it
  without fixing the cause re-creates the incident. When in doubt, report and ask.
- **When a role "hangs", diagnose in this order before touching the model or the prompt:**
  wrapper script (missing `timeout`, missing `flock`/lockfile) → stale lock or zombie process
  from a killed run → process tree holding pipes → only then provider/model latency. Read the
  wrapper, the job's `last_error`, and the last run transcript first; patching the prompt of a
  job whose wrapper re-enters itself fixes nothing.
- **Creative/generation roles run only inside their window.** The execution window (default
  03:00–09:00) is read by the entry script from `NIGHT_START`/`NIGHT_END` env; set those in the
  tracked wrapper, because the runtime copy under `~/.hermes/scripts/` is gitignored — a default
  inside the entry script alone is invisible in git and silently lost on reinstall. Daytime
  wrappers only enqueue (`queue/<role>/*.json`); night wrappers (`--force`) drain the queue.
- **External peer services get exactly two crons**: a submit-window cron (drain) while the
  service accepts tasks, and a collect cron at its release time. Wiring details:
  `communication/peer-agent-hub`.

### Deterministic reconciliation gate (replaces linter-as-gate)

A structural trace linter checks form, not meaning. It will report "clean" on a trace where an agent falsely declared "tests green, all defects fixed". Never wire such a linter as the cycle-closing gate. What closes the cycle is `l3_critic`: a deterministic reconciliation of the agent's numeric claims against machine-readable facts (actual test run, defect registry), where absence of data counts as FAILURE, not success. Run `python3 <scripts>/l3_critic.py <deliverable> <criteria>` before every commit and treat `regress` as a hard stop.

### Sending via a specific profile
Role prompts that call `hermes send` must include `--profile cathedral` so Telegram delivery uses the cathedral profile's bot token and thread (topic 252):
```bash
hermes send --profile cathedral --to telegram:-1004431090317:252 "MEDIA:<path>"
```
Reports go as files (`MEDIA:<path>`), never as raw text.
14. **A once-kind link is single-use — the hand-off must re-arm it.** `hermes cron run <id>`
    on a `kind=once` job fires it once and the scheduler seals it (`state=completed`,
    `enabled=false`); every later `cron run` refuses with "Cannot run: job … is completed
    (terminal)" — a chain of bare `cron run` hand-offs survives exactly one cycle. The
    trigger path must read the registry and, for a terminal or disabled once-link, issue
    `hermes cron resume <id> --run-now` (the sanctioned re-arm: a new occurrence on the
    next tick). Arm links without firing via `resume <id> --at <far-future ISO>`; plain
    `resume <id>` on a paused once-job is not a neutral enable — catch-up semantics can
    schedule a real run. State table, CLI paths and a throwaway-link probe recipe:
    `references/once-job-trigger-lifecycle.md`.

## Watchdog vs slow providers (agent jobs, no --script)

Agent jobs are bounded by the cron watchdog knob `HERMES_CRON_TIMEOUT` (default 600 s, `0` = unlimited), read from the gateway process environment. A run dying with `Operation interrupted: waiting for model response (N s elapsed)` means N crossed that watchdog. Triage order: (1) one-word probe through the exact pinned path (rule 12 above) — minutes on a trivial prompt = provider stall, not prompt cost; (2) if the provider is merely slow, raise the watchdog above the role's measured duration. Script jobs are bounded separately by `cron.script_timeout_seconds`, so raising the agent watchdog never weakens script-slot caps. Runs marked `interrupted` whose timestamps coincide with gateway restarts are session kills, not model failures — check that before blaming the provider.

## Standalone monitoring/alerting jobs (cronjob_manage, outside a swarm)

Rules for single-purpose recurring jobs (SOC checks, net scans, news digests, build gates,
watchdogs) created via the `cronjob_manage` tool:

1. **Prompts must be fully self-contained** — each run is a fresh session with no chat context;
   restate paths, DB names, and the exact send command inside the prompt.
2. **`continuity: true` on dedup jobs** (alerts, news) so each run sees its own previous output
   and only reports what is new.
3. **Deliver strategy**: routine output → `deliver: "local"`; digests/exceptional findings →
   the chat/topic (`deliver: "telegram:<chat>:<topic>"`) or, for conditional alerts, keep
   `deliver: local` and let the prompt send to the topic itself only when something is found
   (avoids spamming the channel every tick).
4. **Don't pin the model unless asked** — jobs follow the main agent model by default; `pinned`
   is only for jobs that must survive later `/model` changes.
5. **Schedule forms**: `every 30m` / `every day at 9am` / cron `0 9 * * *`; `in 30m` is one-shot.
   Prefer staggering unrelated jobs (offset minutes) so they don't share rate limits.
6. **Watchdogs restart via the same command the app uses** (read config from `~/.w420/*.json` /
   `.env` inside the prompt), then verify with a curl `/health` in a follow-up, not in the same call.

## Pitfalls

- **Roles write outside their scope.** Status markers (`# HOT`) end up inside JSON manifests and
  `.git` refs; parsing and `git gc` break later. Parse-check every agent-written file — the repair
  procedure is in the `hermes-config-backup-restore` skill, under `agent-marker-corruption.md`.
- **A role's self-report is not evidence.** "Tests pass", "cycle accepted", "manifest updated"
  must be re-derived from the artifact (run the test, parse the file) before it is treated as state.
- **Restored/imported registries must land paused.** Force `enabled=false`, `state="paused"`,
  `next_run_at=None` before the scheduler sees the file, then enable in stages.
- **Scripts under `~/.hermes/scripts` are one reinstall away from gone.** Keep canonical copies in
  the orchestration repo and symlink `~/.hermes/scripts` to it.
- **A symlinked subdirectory of the scripts dir is blocked by the scheduler.** With
  `~/.hermes/scripts` symlinked to the repo, a `wrappers/` symlink inside it resolves to
  `…/orchestration/wrappers/…` — outside the scripts dir — and every role fails with
  `Blocked: script path resolves outside the scripts directory`. Role scripts must live
  **physically** under the scripts dir (`scripts/wrappers/*.sh`), no symlink hop.
- **`--no-agent` wrappers ignore the job's model pin** unless they forward it: the wrapper must
  pass `model`/`provider` as its own arguments. A wrapper invoking the engine with `"None" "None"`
  silently runs the engine's default chain, whatever the job says it is pinned to.
- **Stagger parallel roles' schedules.** Roles that are siblings (one coder per project) fire at the
  same minute and share the provider rate limit; offset them (0/10/20/30) while keeping the
  in-chain roles sequential by design.
- **Roster gate (`check_roster.py`)**: пин в Hermes = сами значения model/provider в задаче
  (`_job_route_pinned`), поле `pinned` в jobs.json НЕ хранится — `--pin` переписывает значения.
  Paused-роли рой не запускает — их скрипты не валидируются (могут быть в восстановлении).
- **White-list pairs (model, provider), not separate fields.** Space Bunny Alpha
  (`stealth/space-bunny-alpha`, OpenRouter, free, 1M ctx) is the primary — hermes one-shot
  round 6,6 s vs 237 s on deepseek-v4.1-flash (36×). NVIDIA four (deepseek-v4.1-flash,
  glm-5.3, kimi-k3, glm-5.3-flash) = fallback. Disallowed pair → exit 2.
- **A wrapper instance carries the pair it was STARTED with.** Re-pinning jobs does not
  re-pin already-running wrappers — kill the stale wrapper first, then trigger fresh runs.
- **`--script` must be a path, never a command, and relative to `~/.hermes/scripts/`.** A value like `scripts/entry.py --project X`
  produces `Script not found: …`; an absolute or `~/…` path is refused outright by `cron create` ("Script path must be relative to …/.hermes/scripts/") — pass `wrappers/wrapper_x.sh`, not the full path.
- **A rebuilt registry orphans hardcoded handoff ids.** `NEXT_JOB_ID="…"` constants inside wrappers go stale the moment a job is deleted or recreated (`cron create` assigns fresh ids). After any registry rebuild, re-resolve every handoff id against `jobs.json` **by job name**, rewrite the constant, and grep-verify each id exists in the registry — a dead id breaks the chain silently while the role still delivers its own report, so the break is invisible in delivery logs.
- **One local inference at a time.** Roles pinned to a single local llama-server (one GPU, in-memory request queue) must be scheduled into non-overlapping slots (e.g. `0/1/2/3 */4 * * *` for four coders): overlapping schedules serialize inside the server and blow each role's slot budget.
- **Inherited prompt lore hides real rules.** Elaborate role prompts in a swarm often encode
  history that has since been superseded; write the durable rules into the protocol document (and
  the repo), not into the prompt text.
- **The skills index is prefill tax on every cron agent.** Each installed skill is a line in the
  `<available_skills>` system-prompt block; 1000+ installed skills make every one-shot cron run pay
  ~tens of thousands of prefill tokens with no prompt cache to amortize. Trim the swarm's context by
  launching roles with `-t <toolsets-without-skills>` (the skills block renders empty when the agent
  has no skills tool) — or host swarm skills in an isolated profile.
- **A silently hanging primary starves the chain's tail.** An endpoint that neither errors
  (401/404/429) nor answers burns the slot budget on per-attempt timeouts, so the chain never
  reaches its working tail models and every role reports model-chain-exhausted while the
  provider itself is fine. Probe EVERY pair in the chain (`timeout 60 hermes chat -m <model>
  --provider <p> -q 'ok'`) before blaming models — and when the primary hangs, repoint the
  wrappers at a whitelisted working pair, leaving the dead pairs in the chain as fallback
  until their endpoints return.
- **Give the chain room: split the slot budget and continue on a timeout that produced nothing.**
  Per-attempt timeout must be a share of the remaining slot budget (≈60% for the first model) so
  tail models still get time; and a timeout whose role wrote NO artifact on disk must advance to
  the next model instead of exiting the chain — a timed-out model that produced nothing has no side
  effects to replay. Only a timeout with a written artifact or an unknown outcome (rc=75) stops the
  chain, because then replay could double-write.

## Reference

- `references/swarm-audit-checklist.md` — concrete commands for the audit steps above
- `references/once-job-trigger-lifecycle.md` — once-kind trigger semantics, re-arm commands, throwaway-link probe recipe
