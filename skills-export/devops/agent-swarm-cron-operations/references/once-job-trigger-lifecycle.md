# Once-job trigger lifecycle (Hermes cron)

How `kind: once` jobs behave as trigger-only chain links, and how to verify hand-off
mechanics without firing a live role.

## State table and what each CLI path does

| Job state | `cron run <id>` | plain `resume <id>` | `resume <id> --run-now` / `--at <ISO>` |
|---|---|---|---|
| armed (`enabled=true`, `state=scheduled`, run_at far future) | fires at next tick, then seals the job | NOT a neutral enable — catch-up can schedule a real run | re-arms occurrence at now / at date |
| sealed (`state=completed`, terminal) | refuses: "Cannot run: job … is completed (terminal)" | refuses (update_job rejects terminal activation) | re-arm works: new occurrence, fires at next tick |
| disabled, non-terminal | refuses: "Job is paused/disabled; resume it before running" | enables; treat as a potential run trigger | re-arm works |

Rules that follow:

- A once-link is consumed by its FIRST triggered run. A hand-off that is a bare
  `hermes cron run` works for exactly one cycle, then dies on the terminal refusal. The
  hand-off code must read the registry and switch to `hermes cron resume <id> --run-now`
  when the target is `state=completed`/`state=error` or disabled.
- Arm a link without firing it: `hermes cron resume <id> --at 2099-01-01T00:00:00+02:00`
  (the far-future placeholder used by trigger-only jobs).
- Registry edits are not isolated per job — a remove/edit pass has been observed to reset
  `enabled=false` on a *different* job. Re-dump the registry after any remove/edit before
  declaring the chain armed.

## Where the semantics live

Source of truth is the cron module, not intuition:
`~/.hermes/installs/<install>/environments/<env>/workspace/cron/jobs.py` — `trigger_job`
(what `cron run` calls), `rearm_oneshot` (what `resume --at/--run-now` calls),
`is_terminal_job` (`state in {completed, error}` for once-kind). The refusal messages
themselves name the sanctioned command — read them instead of guessing.

## Probe recipe: prove hand-off mechanics on a throwaway link

Never test hand-off semantics on a live role — a real trigger runs the full role slot.
Create a disposable echo link and drive it through the whole lifecycle:

```bash
# 1. harmless script under the profile scripts dir
cat > ~/.hermes/scripts/lv_chain_probe.sh <<'EOF'
#!/bin/bash
echo "probe run at $(date -Is)" >> "$HOME/.hermes/cache/scratch/lv_probe_runs.log"
EOF

# 2. disposable once-job, armed at the far future
hermes cron create "2099-01-01T00:00:00+02:00" \
  --name __lv_chain_probe --script lv_chain_probe.sh --no-agent --deliver local "probe"

# 3. consume it: runs the echo, then seals (enabled=false, state=completed)
hermes cron run <probe_id>

# 4. run the REAL hand-off function against the sealed probe — it must pick
#    `resume <probe_id> --run-now`; the next scheduler tick (<=60 s) runs the echo again
cd <engine_dir> && python3 -c "
import living_code_agent_wrapper as eng
eng.trigger_next_cron_job('<probe_id>')"

# 5. verify the second run in lv_probe_runs.log, then clean up EVERYTHING
hermes cron remove __lv_chain_probe
rm ~/.hermes/scripts/lv_chain_probe.sh <engine_dir>/trigger_<probe_id>.log
```

Two lines in the probe log = the chain's hand-off survives repeated cycles.
