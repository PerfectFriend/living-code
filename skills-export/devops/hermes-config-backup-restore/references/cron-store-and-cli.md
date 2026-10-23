# Cron store & CLI — the parts that are not obvious

## Store

- Path: `~/.hermes/cron/jobs.json` (single file, plain JSON). **There is no `hermes cron export`** —
  copy the file. Restoring = copy back.
- Fields seen on jobs (clone an existing job's shape when writing by hand):
  `id`, `name`, `schedule{expr,...}`, `prompt`, `script`, `no_agent`, `workdir`, `skills`,
  `model`, `provider`, `deliver`, `failure_deliver`, `repeat{times,completed}`, `enabled`,
  `state`, `next_run_at`, `paused_at`, `paused_reason`, `last_status`, `last_error`,
  `failure_streak`, `created_at`.
- Importing a foreign registry: set `enabled=false`, `state="paused"`, `next_run_at=None` on
  every job first, so a scheduler tick can never fire an unrestored swarm.

## CLI surface

`hermes cron {list,create|add,edit,pause,resume,run,remove|rm|delete,status,runs|history,incidents,notepad,doctor,tick}`

- `create` accepts: `--name --deliver --failure-deliver --repeat --skill --script --no-agent
  --monitor-script --monitor-url --workdir --model --provider --pin --reasoning-effort
  --continuity --paused --paused-reason` (positional: `schedule [prompt]`).
- `edit` accepts the same plus `--agent` (leave script-only mode), `--pin|--unpin`,
  `--add-skill/--remove-skill/--clear-skills`, `--continuity/--no-continuity`.
- `--script` is a path **relative to `~/.hermes/scripts/`** (subdirectories allowed).
  Absolute paths and shell command strings are rejected at run time with `Script not found`.
- `--deliver local` suppresses delivery; `local` for `--failure-deliver` suppresses failure
  notices entirely. Use `--failure-deliver` to keep routine success off the chat channel.
- `--continuity` lets a run see the job's own previous output — useful for long-running
  role jobs, unnecessary for stateless exports.
- `hermes cron run <id>` schedules a run for the next tick (explicit runs bypass pause).
- `hermes cron tick` runs due jobs once and exits — handy for testing schedules without waiting.
- `hermes cron doctor` / `incidents` / `runs` are the health surfaces; `notepad` is durable
  key/value state across runs of the same job.

## Drift-skip

A job whose `model`/`provider` disagree with (or are missing relative to) the global inference
config is marked unpinned and skipped with `drift_skip: global inference config drifted`.
Always set both fields plus `--pin` when the job must run on a specific model.

## Scheduler process

The scheduler runs inside the gateway process (`hermes gateway run`). Cron jobs therefore need
the provider key visible to *that* process, not just to an interactive shell — check
`hermes auth list` for the provider and its source (`env:VAR`) before blaming the model pin.
