---
name: unattended-service-operations
description: "Use when an always-on service must stay up unattended."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata.hermes:
  tags: [systemd, availability, watchdog, logging, disk, cleanup, operations]
  related_skills: [linux-desktop-session-repair, systematic-debugging]
---

# Unattended Service Operations

For services that run 24/7 with nobody watching: an alarm system, a node, a
bridge. Covers the three failure modes that share one root cause — nobody is
present when it breaks, and the evidence is destroyed by the time anyone looks.

Availability diagnosis (the ~90 s stall cycle), log growth that eats the disk,
and repo hygiene that removes junk without touching data.

## Core rule

**A service reporting `active` is not evidence it works.** Compare
`ExecMainStartTimestamp` against wall clock and require `NRestarts=0` after a
settling period. A process wedged mid-request serves nothing and still reports
`active`, which is why these failures survive a casual check.

**A unit that exited cleanly is not evidence it is running either.**
`Restart=on-failure` deliberately ignores exit code 0, so an application that
quits normally — a GUI whose last window closed, a tray app whose event loop
ended — leaves the unit `inactive (dead)` with `status=0/OK` in the journal.
That reads like a normal stop, and `NRestarts=0` looks healthy. Check that the
process still exists *after* the settle period, not merely that the unit is
active at the instant you look.

**A unit that spawns a child daemon kills it by default.** `KillMode=control-group`
(the default) signals every process in the unit's cgroup, so stopping or
restarting the supervisor takes the child with it — silently contradicting a
unit comment that promises the child survives. Set `KillMode=process` when the
unit's whole purpose is to outlive a restart of its supervisor.

## 1. Availability: the fixed-interval stall

**Signature.** The service is unreachable in fixed ~90 s cycles, forever.
Between cycles everything looks healthy.

**Read the cycle, don't chase the symptom.** A uniform period means something
is timing out and retrying. Multiply it out: at `StartLimitBurst=5` in a
300 s window, a 90 s restart loop lands the unit in `failed` within ~7 minutes
and it never recovers without a human. That interaction is part of the bug,
not a separate config nit — a watchdog masking a stall is not a watchdog
surviving it.

**The most common cause is blocking I/O inside `async def`.** Any socket call,
device query, or codec invoked directly in a coroutine freezes *every*
request — including the health endpoint. The watchdog then reports a hang that
is really an unbounded queue. Fix with `await asyncio.to_thread(...)`.

**Verify with the broken state intact.** Do not repair the failing dependency
and then test: the broken dependency *is* the case that failed.

```bash
for i in $(seq 1 20); do
  curl -s -m 6 -o /dev/null -w "%{http_code} %{time_total}s\n" \
    http://127.0.0.1:8000/health; sleep 2
done
systemctl show -p NRestarts --value <unit>   # want 0
```

Require worst-case response in the tens of milliseconds, not merely
"eventually 200", and confirm the watchdog timestamp advances across a sleep so
you know the watchdog itself is alive.

**Find the outlier, not just the offender.** When one module mishandles async,
grep its siblings for the correct pattern. In a real codebase every service
wrapped blocking calls properly *except one*, which is why only that module's
dependency was fatal.

## 2. Disk: unbounded logs beat every other cause

Rank the tree by size and read the top entries. A single log file with no
rotation routinely outweighs the entire source tree — in one case 1.6 GB/day
against a few MB of application code.

**A redaction filter cannot fix log volume.** A handler filter sees a record
only after it is built, so the cost is already paid, and noisy libraries emit
messages whose *content* changes per call (memory addresses), so no content
match is stable. Silence at the **logger**, raising each noisy library's own
level, so the project's own debug lines survive:

```python
def silence_noisy_libraries(prefixes, level=logging.INFO):
    for name in prefixes:
        logging.getLogger(name).setLevel(level)
```

A root-level `basicConfig(level=DEBUG)` is what turns this on for every library
at once.

**But listing logger names by hand does not survive a layered library.** A
layered library creates a distinct fully-qualified logger from each of its
classes at import time — the engine logs as `X.engine.Engine`, the ORM as
`X.orm.mapper`, `X.orm.relationships.RelationshipProperty`,
`X.orm.strategies._LazyLoader` — and pinning the parent leaves every one of
them untouched. Silencing one then surfaces the next, so the list never
converges. Walk `logging.Logger.manager.loggerDict` and pin by prefix instead.

Three layers are required, and level pinning alone is not one of them:

1. **Handler ceiling.** A plain `FileHandler` has no size limit at all, so a
   regression is unbounded. Use `RotatingFileHandler(maxBytes=32<<20,
   backupCount=3)` so the worst case is a dropped oldest file.
2. **Logger level**, pinned by prefix via the registry.
3. **The emit source itself.** A library that echoes at `INFO` is not caught
   by a `WARNING` pin; the switch behind it must come off, which usually means
   separating an `echo=settings.debug` from the service-wide `debug` flag.

**Fix the writer before or alongside clearing the file, or it refills.**

**Measure growth by timestamp, not by file size.** `:> log` against a file the
service owns fails silently and returns success, so a before/after size reads
as "fixed" while the file keeps growing. Mark a start time and count bytes
written after it.

**Before believing any measurement, confirm the restart actually reloaded your
edit.** A service holds the old module until it restarts, so edits made after
`ActiveEnterTimestamp` are not being tested — and a result that got *worse*
after an improving change is this bug until proven otherwise.

**Truncate in place when a process holds the file open:** `:> file` keeps the
inode and the writer's fd; `rm` breaks it and the service keeps writing to a
dead inode.

**Logs written by a service account need root.** Check ownership *before*
promising the cleanup — `stat -c %u`. See `linux-desktop-session-repair` for
the sudo boundary and the rule about not retrying an unanswered prompt, and
`linux-access-provisioning` when the job is creating the service account itself
rather than fixing something it left behind.

**A service account that cannot log in fails at the worst moment.** Before
trusting an account to answer a restart, a remote deploy, or an unattended
callback, confirm the password is actually set (`/etc/shadow` holds a hash, not
`!`) and that ageing will not force a change on first login. An account created
with `useradd` alone passes every `id` check and cannot authenticate.

## 3. Repo hygiene: size ranks candidates, it never convicts them

Junk and user data are indistinguishable by size. Prove each candidate
disposable before deleting:

1. `git ls-files <path> | wc -l` — zero means nothing is recoverable from git.
   `git check-ignore -v <path>` confirms it was never meant to be tracked.
2. Diff archived copies against the live tree; only files existing *solely* in
   the archive make it undeletable.
3. **For databases, compare row counts and date ranges, not filenames.** Two
   files named `*.db` mean nothing until you know which one the service opens
   and whether the older holds a gap in history:
   ```bash
   systemctl show -p WorkingDirectory --value <unit>    # which DB is live
   sqlite3 old.db 'select max(created_at) from events'  # where history stops
   ```
   An old-looking database is frequently the only copy of a period's history.

**Archive, don't delete, on anything ambiguous** — a dated directory plus a
`.gitignore` comment saying what it is and when it can go. Then the judgement
call stays the user's, and a misjudgement costs nothing.

**Judge "dead" by what drives it, not by whether it imports.** A watchdog
polling a status file that no writer produces is dead while importing cleanly.

**Report what was freed, and what is still theirs to delete.** Name the
archived items explicitly rather than folding them into a total.

## References

- `references/library-log-noise.md` — capping a service that logs without
  bound: the three-layer fix (handler ceiling / prefix-walk logger pinning /
  the emit source), why hand-listed logger names never converge on a layered
  library, measuring growth by timestamp when truncation is not permitted, and
  the restart-mtime check that catches measuring stale code.

## Pitfalls

- Do not delete on the strength of size alone — size ranks, it never convicts.
- Do not report a cleanup as done before discovering it needs root.
- Do not rank candidates and report the largest as the cause without reading
  what is inside it. The largest item is usually a *symptom* of an active
  writer; deleting it alone lets the tree regrow, and the user sees the
  "cleanup" as a failure a week later. Separate one-shot bulk (backups,
  caches, reports) from per-second growth (logs), and fix the growth first —
  the bulk is then a detail.
- Do not name the cause from a file's *first* line and stop: the head of a
  log shows the first library, and the ones behind it are revealed only after
  each is silenced. Re-measure after every change until a window is clean.
- Do not measure growth from file size after attempting a truncate you had no
  permission to perform.
- Do not fix the failing dependency and then verify against a healthy system.
- Do not trust `active`, "200 eventually", or a single probe as verification.
- Do not read `inactive (dead)` with `status=0/OK` as a normal stop. Under `Restart=on-failure` a clean exit is the failure mode that never triggers a restart — verify the process still exists after the settle period, and find what made the application quit instead of restarting it into the same exit.
- Do not let a unit's default `KillMode=control-group` quietly take the child daemon down with its supervisor when the unit promises the child survives.
- A negative value from a `getattr(obj, "_x", time_call())` fallback is a bug
  in its own right: the fallback calls the clock a second time and becomes the
  start. Clamp anything a watchdog consumes.