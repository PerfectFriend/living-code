# Changing the model on existing cron jobs

Cron jobs do NOT have a `model`/`provider` argument in `cronjob_manage`. The only
lever is `pinned`:

- `pinned=true` snapshots the CURRENT main agent model + provider onto the job
  (`hermes model` / `/model` changes then never touch it).
- `pinned=false` releases the lock; the job follows the main model again
  (its stored `model`/`provider` become `null`).

## The trap

`pinned=true` on an ALREADY-pinned job is a no-op — it does not re-snapshot the
current main model. So "pin the new model everywhere" silently does nothing if
the jobs are already pinned to the old one. You must unpin first, then re-pin:

```
update(job_id, pinned=false)   # model/provider -> null (follows main)
update(job_id, pinned=true)    # model/provider -> current main pair
```

Set the main model to the target pair BEFORE the second call, otherwise you
snapshot the wrong model. Both calls must be sequential — issue each as its own
`tool_call` invocation (local tools do not batch; only `connectors__*` batch).

## Bulk edits

- One job = 2 calls. For N jobs that is 2N sequential tool invocations.
- Prefer `action=list` once, then work through job_ids; never guess IDs.
- `update` echoes the WHOLE job object (including huge `last_error` strings from
  failed script jobs). Expect multi-KB results and spillover files; parse the
  on-disk store instead of re-listing when you only need to verify.

## Verify from disk, not from the tool echo

Jobs live in `$HERMES_HOME/cron/jobs.json` (`{"jobs": [...], "updated_at": ...}`);
each entry has `id`, `model`, `provider`, `no_agent`, `script`, and the
pre-pin `model_snapshot` / `provider_snapshot`. Read it directly to confirm the
whole fleet in one cheap call:

```python
import json
d = json.load(open(os.path.expanduser('~/.hermes/cron/jobs.json')))
print([(j['id'], j['model'], j['provider']) for j in d['jobs']])
```

## Jobs that don't need a model

`no_agent=true` jobs run `script` with no LLM — their `model`/`provider` are
ignored at fire time. Changing them is harmless housekeeping; the jobs that
actually depend on the pair are the `no_agent=false` ones.
