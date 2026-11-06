# Recurring self-health + maintenance cron (Hermes)

Recipe for a cron job that periodically checks Hermes' own health and does light maintenance while pausing all other jobs, so nothing interferes.

## Create

```bash
hermes cron create "0 */4 * * *" --name self-health-maintenance --script self_health.sh --no-agent --deliver local
# 0 */4 * * * = 6 runs/day at 00,04,08,12,16,20
```

`--no-agent`: the script IS the job, its stdout is delivered verbatim. `--script` must live under `~/.hermes/scripts/`.

## Script contract (see `scripts/self_health.sh`)

1. Health checks, all cheap and read-only: `pgrep -f "gateway run"`, `pgrep -f cron.scheduler`, `PRAGMA quick_check` on state.db in `mode=ro`, `free -m`, `df -h ~`, and "telegram polling recovered" within the recent tail of `~/.hermes/logs/gateway.log`.
2. Maintenance window: parse active job ids from `hermes cron list` (`^  [0-9a-f]{8,12} \[active\]`), `hermes cron pause <id>` each EXCEPT own id (embed the id returned by `cron create` into the script as SELF_ID via sed — a job must never pause itself), run maintenance, then `hermes cron resume <id>` all paused.
3. Maintenance (all safe with a live gateway, WAL mode): delete unpinned sessions older than N days via the `hermes sessions delete --yes` loop (see `references/state-db-maintenance.md` — prune alone misses non-ended sessions), delete completed `gateway.admission.result.%` rows from state_meta, `PRAGMA wal_checkpoint(TRUNCATE)`.
4. Append everything to `~/.hermes/logs/self-health.log` with timestamps.

## Hard rules

- NEVER stop/restart the gateway (or `pkill -f "gateway run"`) from inside a cron job or a gateway-served session — SIGTERM propagates to the caller. Deep VACUUM stays a manual maintenance-window operation in a separate owner shell (see state-db-maintenance.md).
- After creating: verify with `hermes cron list | grep -A4 <name>`, then run the script once by hand (`bash ~/.hermes/scripts/self_health.sh`) and read the log to confirm the pause → maintain → resume cycle completes and all jobs are active again.
