# Swarm audit — concrete commands

Run these before proposing any change to a running swarm. Each step names what it proves.

## 1. Registry and role grouping

```bash
hermes cron list                 # roles, schedules, paused/active state
hermes cron status               # is the scheduler alive at all
python3 - <<'PY'
import json, collections
jobs = json.load(open("/home/USER/.hermes/cron/jobs.json"))["jobs"]
print(len(jobs), "jobs")
print(collections.Counter(j.get("schedule", {}).get("expr") for j in jobs).most_common())
print("no_agent:", sum(1 for j in jobs if j.get("no_agent")),
      "| agent:", sum(1 for j in jobs if not j.get("no_agent")))
print("no script:", sum(1 for j in jobs if not j.get("script")))
PY
```

## 2. Who is actually failing

```bash
hermes cron doctor
hermes cron incidents
hermes cron runs <job_id> --limit 5     # per role: status, model used, drift_skip
```

Plus the registry columns (`last_status`, `failure_streak`, `last_error`) for every role at once —
recurring signatures are listed in the skill body.

## 3. Does the work product match the effort

```bash
ls <artifact_dir> | sed -E 's/^(coder|auditor|lord|producer|searcher|professor)[-_.].*/\1/' \
  | sort | uniq -c | sort -rn
```

A skewed ratio (research ≫ build) is a design finding, not a curiosity.

## 4. Is the claimed state real

```bash
python3 -c "import json;d=json.load(open('<project>/STATE.json'));print({k:d.get(k) for k in ('status','hot_files','updated_at','completion_pct')})"
git -C <project> log --oneline -5
```

Stale `updated_at` next to fresh commits → the manifest is decoration; treat role claims about it
as unverified.

## 5. Who touches the scheduler and the handoffs

```bash
grep -rn "hermes cron\|cronjob" <scripts_dir>            # scheduler manipulation by roles
grep -rn "cron run\|TRIGGER_\|\.done\." <scripts_dir>  # handoff mechanism
grep -rln "# HOT\|# COLD" <scripts_dir>                 # marker writers
```

## 6. What is missing before a revival can work

- every `--script` referenced by a job resolves under `~/.hermes/scripts`;
- every role has `model` + `provider` (and `--pin` where required);
- every `workdir` exists;
- no prompt carries hardcoded machine paths (`C:\`, an old home, a renamed project directory).
