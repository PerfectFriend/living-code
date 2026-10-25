---
name: live-deployment-readiness-audit
description: Use when judging if a running service is test-ready.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [devops, audit, deployment, readiness]
    related_skills: []
---

# Live Deployment Readiness Audit

## When to Use

Use when asked whether a deployed system is ready, working, or broken — before
physical/integration testing, after a network or host change, or when alarms fire
without an obvious cause.

## Overview

Class-level skill for answering "is this system ready to test?" against a system
that is already deployed and running — service units, live databases, device
networks, model pipelines. The failure mode this prevents is declaring a healthy
system broken (or a broken one ready) because a single alarming-looking artifact
was read without context.

The core discipline: **every alarming signal has a benign twin, and the two are
distinguished by timestamps and addresses, not by severity.** Establish context
before interpreting any signal.

## Audit Order

Work top-down. Each step can invalidate conclusions from the steps below it, so
never interpret a symptom before establishing its context.

### 1. Service facts

```bash
systemctl is-active <unit>
systemctl show -p ExecStart --value <unit>              # interpreter, cwd, port
systemctl show -p ActiveEnterTimestamp --value <unit>
```

`ExecStart` is the authority for interpreter, working directory, and port. Any
smoke test — importing a library, loading model weights, calling an SDK — MUST
run under that interpreter. A venv activated in your shell is a different
interpreter and will raise ImportError for packages the service imports cleanly.
That is a false alarm about your test, never evidence of a deployment defect.

Prefer the running service's own startup output as proof a subsystem initialized.
It loaded in the real process with real dependencies; a shell smoke test is
strictly weaker evidence.

### 2. Timestamp logs before reading them

```bash
ls -l --time-style=full-iso <logdir>/*.log
```

Compare each log's mtime against the service start time. A traceback older than
the current start is a resolved historical event. Reading it as live state sends
you chasing a bug that was fixed weeks ago.

### 3. Measure log growth, never extrapolate from mtime

Dividing file size by time since last write overstates the rate by orders of
magnitude, because mtime reflects only the most recent append.

```bash
s1=$(stat -c %s app.log); sleep 60
s2=$(stat -c %s app.log); echo "$((s2-s1)) bytes/min"
```

Extrapolate from the measured delta. State the window used.

### 4. Attribute log noise by logger before optimizing

```bash
grep -aoE '\[[A-Za-z_.]+\]' app.log | sort | uniq -c | sort -rn | head
```

Client SDK retries (`unable to connect ... retry N/5`) appear only while the
target is unreachable. They are a *symptom* of connectivity, not an independent
logging bug — suppressing them hides the real fault. Fix the connectivity, or
narrow the filter to that logger specifically, never blanket-suppress.

Also check recency per logger: a logger that stopped writing days ago is not part
of the current noise even if it dominates a historical sample.

### 5. Reachability: subnet before device

```bash
ip -4 addr | grep 'inet '
```

A host on a different subnet from its devices makes every device read as
offline — identical to dead hardware at the application layer. Rule this out
before touching device logic.

**The criterion is an address in the devices' subnet, not a specific interface.**
Wireless is equally valid to Ethernet. Never report a missing address on one
interface as a blocker when another interface carries the traffic.

When the user has said the network is expected to return, treat unreachability as
a temporary environmental condition: state the single check that must pass once
it does, and do not present it as a defect in the system.

### 6. Dependencies

Check for optional helpers the code may shell out to (`nmap`, `arp-scan`,
`avahi-browse`) and note whether their absence actually degrades the code path
or breaks it. Record what is missing factually; let the user decide whether to
install. Missing optional tooling is a note, not a finding.

### 7. Live data, read-only

Query the live database read-only and compare before concluding two copies are
duplicates. Timestamps and content decide, not filename. Archive snapshots are
deliberate — deleting one on the assumption it is a duplicate destroys history.

### 8. A listening port proves the service, not the interface

A live PID and a bound port are evidence about the *backend*. They say nothing about
whether the UI the user will touch ever renders: a GUI process can bind its port
correctly and still show no window (compositor-only session, no window on the
inspectable display tree).

- Treat "port listens" and "window appears" as two separate checks with two separate
  verdicts — one cannot stand in for the other.
- On a compositor-only (Wayland) session the classic X-tree inspection returns an empty
  tree for a running app. That is a property of the display stack, not evidence that the
  app failed; capture the compositor's own screen instead, and if the window is not in the
  frame, report the UI as unverified rather than as broken.
- Anything that needs eyes on glass (gestures, rendering, layout) belongs in the
  "requires the physical stand" column, not in the verified one.

## Delivering the Verdict

Split findings into two labelled classes, always both, even when empty:

- **Verified here** — code paths, config loading, tests, service state, log rates.
  State the evidence.
- **Requires the physical stand** — live frames, real device I/O, end-to-end
  events, outbound delivery. Name the specific sequence that remains unproven.

Rules for the write-up:
- Never present stand-dependent behaviour as working.
- Never let the untestable part sink the part that was actually checked.
- Mark a component ready only when its own evidence supports it; do not promote a
  connected component (engine) to cover for an unconnected one (monitor) unless
  code proves they share a path.
- Never attribute a MAC, IP, or device identity you have not traced to a
  specific record — say "MAC-like values found, attribution unconfirmed."
- Close with the concrete next action and what it will prove.

## Handling Secrets

Credentials for cameras, actuators, bots, and devices are encrypted at rest.
Report them as `[REDACTED]`; never echo decrypted values, credentialed URLs, or
device identifiers into a report or into chat. An audit that itself leaks is a
worse defect than the one it reports.

## Support Files

- `references/ready-verdict-playbook.md` — worked audit sequence, the
  benign-twin table for common alarming signals, and the verdict template.