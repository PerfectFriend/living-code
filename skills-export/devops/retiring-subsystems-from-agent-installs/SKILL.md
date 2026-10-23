---
name: retiring-subsystems-from-agent-installs
description: Purge every layer an agent reads. Scope the blast radius.
version: 1.0.0
author: Hermes Agent
license: MIT
category: devops
tags: [hermes, cleanup, purge, retirement, skills, memories, cron, systemd, scope]
metadata:
  hermes:
    tags: [hermes, cleanup, purge, retirement, skills, memories, cron, systemd, scope]
    related_skills: [hermes-config-backup-restore]
---

# Retiring a subsystem from an agent-driven install

Removing a service, model runtime, or helper from a machine that an agent also reads.
The code is the easy half: an agent-driven install re-reads its own skill files, memories,
and unit definitions every run, so any layer still *instructing* it to use the retired
thing will bring it back with no user request. Binary gone is not done.

## When to Use

- "kill it everywhere", "remove all mentions", "I asked to kill it and it keeps coming back"
- A component is banned as a provider, fallback, or service and keeps getting launched
- Auditing whether a retired subsystem left any live launch path
- Distinguishing agent-owned references from a user's deliberate manual tooling

## Always-on rules

- **Backup before every destructive edit.** Config, cron registry, and the skills tree,
  to a timestamped archive outside the skills root.
- **State the scope boundary back before deleting.** The request means the layer the user
  named, not the whole machine.
- **Never run `sudo` to finish a purge without asking.** Root-owned items (system unit
  dirs, snap packages) get listed as pending-approval, never assumed.
- **A high-RSS process that is merely unrelated gets reported, not killed.** A memory
  budget is not licence to widen the blast radius.
- **Report per-layer, not a single "done".** The user needs to see which layers were
  checked and which are clean, and a silent "done" hides the one layer you skipped.
- **Verify a grep hit before acting on it.** Diagnostic text that says a thing does NOT
  exist, and your own ban sentences, both match a naive grep. Read the line.

## Procedure

### 1. Back up
```bash
tar czf ~/.hermes/cache/scratch/<tree>-before-<change>-<ts>.tar.gz ~/.hermes/skills
cp ~/.hermes/config.yaml ~/.hermes/cache/scratch/config.yaml.bak.<ts>
cp ~/.hermes/cron/jobs.json ~/.hermes/cache/scratch/jobs.json.bak.<ts>
```

### 2. Fix the scope, out loud
Enumerate every process and file that references the subsystem, then sort into
**in scope** (agent-owned: config, cron, skills, memories, agent-installed units) and
**deliberately spared** (things the user described as manual tooling, unrelated heavy
processes). Ask before anything ambiguous or root-owned.

### 3. Audit every instruction layer, not just the config
A zero-match grep of the main config file proves nothing about the rest:

| Layer | What to grep |
|---|---|
| Main config | `~/.hermes/config.yaml` |
| Skills | every `SKILL.md` + `references/*.md` under the skills root |
| Memories | memory store files — prose, so grep the name AND generic service terms |
| Cron | the jobs JSON, for jobs that start it or reference it |
| Autostart | user AND system unit dirs; confirm `masked` (`-> /dev/null`), not just `disabled` |

### 4. Purge by category
- **Skills named after the subsystem** → delete whole. They teach nothing else.
- **Reference/how-to files** carrying launch commands (`systemctl start …`, provider YAML
  blocks) → delete.
- **Preference skills that mention it in passing** ("keep X locally for code review") →
  this is the one most often under-served, because the file's real topic is something
  else, yet it is exactly what the agent reads. Rewrite the sentence IN PLACE to state the
  ban and its reason. Do NOT append an "UPDATE:" note under guidance that still reads as
  a recommendation — fix the sentence that misled.
- **Purge dangling pointers**: `related_skills` lists, usage/recency caches, and any
  reference to a directory just deleted.

### 5. Close the autostart paths
Remove shim/wrapper units the agent installed; mask units that must stay on disk. `masked`
means symlink to `/dev/null`; `disabled` still allows a manual or dependency-triggered
start. Record which unit dirs need sudo and are therefore pending.

### 6. Verify and report
Re-run the layer audit. Emit a table of per-layer counts plus the deliberately-sparred
list with reasons, and confirm the exclusions are still untouched (PIDs alive, mtimes
unchanged) — a user who said "everywhere" needs positive proof of what was spared.

## Pitfalls

- **Stopping at the config file.** The main config is often already clean while skills and
  memories still prescribe the thing; the user experiences this as "it ignores me".
- **Appending a correction instead of editing the misleading line.** Guidance that still
  reads as a recommendation keeps being followed; a note underneath does not neutralize it.
- **Grepping only the exact name.** Prose memories and skill bodies reference the concept
  ("local inference", "fallback provider"), not the binary name — match the concept too.
- **Trusting `disabled`.** A disabled unit can still be pulled in by a dependency target or
  a manual start; mask it.
- **Sweeping in high-RSS bystanders.** Unrelated heavy processes are the most common source
  of a cleanup that the user has to roll back.

## Supporting files
- `references/agent-knowledge-layers.md` — extended grep patterns and per-layer removal
  recipes for skills, memories, cron, and units.
