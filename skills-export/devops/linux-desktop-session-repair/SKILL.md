---
name: linux-desktop-session-repair
description: "Diagnose and repair a broken Linux desktop session."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [linux, desktop, kde, plasma, wayland, x11, crash, coredump, systemd, fontconfig, troubleshooting, runbook]
    related_skills: [systematic-debugging, desktop-app-rendering-debugging, system-disk-cleanup]
---

# Linux Desktop Session Repair

## When to use

The user reports the desktop is broken: no panel, black screen, nothing paints,
apps die the moment they open, the session comes up and collapses, or a shell
component keeps restarting. Also use it when a previous fix worked and the
symptom came back — a recurring desktop failure is a signal to find the trigger,
not to re-apply the last patch.

**On this machine specifically:** the user says "plasma broken again, fix it
please" — don't start from steps. Read the machine-specific runbook first and
carry out its one-line answer, then verify with the probes in this skill. The
runbook is `references/plasma-repair-runbook.md` and it answers the usual case
in five seconds.

## Core rule

**Find which layer is dead before touching any config.** A missing process is a
crash; a running process that paints nothing is a configuration or compositor
problem. The two have disjoint fixes, and guessing between them wastes the session.

Corollary: **correlate across processes before theorising.** See step 3 — it is the
single highest-yield move in the whole procedure.

## Step 1 — Establish what is actually alive

```bash
ps -eo pid,ppid,stat,etime,cmd | grep -Ei 'plasmashell|kwin_|kded|ksmserver|startplasma|gnome-shell|mutter' | grep -v grep
```

**Pitfall — your shell is usually not the desktop session.** An agent shell
commonly runs on a different tty than the graphical session, so `systemctl --user`
talks to the wrong bus or no bus. Point it at the session's user manager first:

```bash
export XDG_RUNTIME_DIR=/run/user/$(id -u)
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus
```

Then read the unit state:

```bash
systemctl --user status plasma-plasmashell.service --no-pager   # or the DE's equivalent
```

Interpretation:

| Observation | Meaning | Go to |
|---|---|---|
| Shell process absent, compositor present | Shell SEGV crash loop | Step 2 |
| `Active: failed (Result: core-dump)` + `Start request repeated too quickly` | Confirmed crash loop, gave up | Step 2 |
| All processes present, nothing paints | Config / compositor / driver | Different path — do not chase coredumps |
| No session at all | Login manager or session start | Check the display manager, not the DE |

## Step 2 — Read the crash, not the error spam

```bash
journalctl --user -b --no-pager | grep -iE 'KCrash|core-dump|SIGSEGV' | tail -20
```

**The coredump processor already writes symbolized stack traces into the user
journal. You do not need gdb, and you do not need `coredumpctl` to read frames.**

```bash
journalctl --user -b --since '<crash time>' --until '<crash time + 3s>' \
  | grep -A 30 'Stack trace of thread <PID>'
```

**Pitfall — frames 0–2 are never the bug.** Every Qt/KDE crash begins with
`__pthread_kill_implementation` → `raise` → `KCrash::defaultCrashHandler`; that
is the crash handler reporting, not the fault. The real fault starts around
frame 3–4. Read past the handler or you will chase the wrong library.

## Step 3 — Correlate the stacks across processes

```bash
coredumpctl list --no-pager
```

Take **every** entry from the same boot and compare their deep frames.

- Two or more *unrelated* applications crashing with the same deep frames means
  the fault is in a **shared library**, not in any one app. This collapses the
  search space from "the desktop is broken" to "one `.so` is broken", and it is
  usually correct within one step.
- A single application crashing alone is an application bug; skip to step 4
  scoped to that app.

In this situation the crashing apps are typically anything that draws text —
shell, terminal, editor — because the shared layer sits under text shaping.

## Step 4 — Do not believe "missing file" log lines

A message such as `Could not find required file "mainscript" for package ...`
reads like deleted package files and sends you into a packaging investigation
that can occupy a whole session for nothing.

Verify before you commit to that theory:

```bash
dpkg -V <package>                 # checksums/missing for files the package LISTS
dpkg -S /path/from/the/complaint
```

**The rule: a "missing file" message from a package-managed tree is evidence of
corruption only if the package's own file list says the file should exist.**
If `dpkg -V` is clean and the shipped `.deb` agrees, the message is noise.

Confirm by reading the actual archive rather than reasoning about it:

```bash
apt-get download <package>
dpkg -c <package>.deb | grep <offending-path>
```

Worked example worth remembering: Plasma applets whose `metadata.json` carries
`X-Plasma-RootPath` take their QML from a compiled plugin, so **no
`contents/ui/main.qml` is expected on disk** — the package ships `metadata.json`
only. A `mainscript` complaint about such an applet is normal, not damage.

## Step 5 — Pin the fault to the lowest common layer

Take the shared library from step 3 and exercise it **directly, with its own
CLI, outside the crashing framework**. A CLI that returns self-inconsistent
output proves the state is corrupt at that layer and exonerates everything above it.

The tell is an answer that contradicts itself — e.g. a font query answering with
a file whose reported family does not match the family that was asked for, or a
generic family resolving to a web font. Self-contradictory output from a
low-level tool is a corrupted-state bug, not a bug in its callers.

## Step 6 — Fix, then actually verify

1. Apply the smallest fix that addresses the layer identified in step 5.
2. Re-run the probe that was red. It must be green.
3. Restart the crashed unit, then **wait ~25 seconds** and re-check:

```bash
systemctl --user show <unit> -p MainPID -p NRestarts -p ActiveEnterTimestamp
journalctl --user -b --since '<restart time>' | grep -icE 'KCrash|core-dump|SIGSEGV'
```

**Pitfall — do not accept "active" as success.** A unit that starts and segfaults
1.6 seconds later reports `active` in the moment and dies before you look again.
Require `NRestarts=0` after a settling period, and require zero new crash lines
in the journal since the restart.

## Step 7 — Block the relapse, do not just re-fix

A fix that holds only until the next trigger is not a fix; expect the user to
report the same failure again.

1. Identify what re-breaks the state.
2. Block the writer if a reader is stuck on a format — a reversible user-level
   guard beats removing a distro package.
3. Verify the guard actually blocks: attempt the write and confirm it is denied.
4. Re-verify the system still resolves correctly after arming the guard. A guard
   that breaks correct behaviour is a new outage.
5. **Prove the guard against the last remaining candidate.** Enumerate what can
   still reach the guarded path (for flatpak: `filesystems=home` in
   `/var/lib/flatpak/app/*/*/active/metadata`), then *actually launch each one*
   with the lock armed and confirm the state is unchanged. This is the only test
   that answers the user's real question — "is it safe now?" — and it ends an
   open investigation without needing to name a culprit.

**Pitfall — your own diagnostics are the most frequent trigger, and the guard
log will not tell you so.** A repair daemon records *that* the state broke, not
*who* broke it. Scripts written to investigate a cache guard typically do
`chmod 755; rm -rf; mkdir` against the live directory to force a rebuild — which
is precisely the corruption the guard exists to stop. Every such run produces a
genuine-looking alert.

So when a recurrence appears in the log, **check your own recent commands
before believing it is a fresh external attack.** Write investigation scripts to
operate on a copy or an isolated `XDG_CACHE_HOME`, never the guarded path.

## Killing your own shell while testing

Test harnesses that hunt processes by command-line pattern (`pkill -f`,
`pgrep -f`) will match **the test script's own command line**, which contains
that pattern as an argument. The result is a self-inflicted `SIGKILL`/`SIGTERM`
that looks like a mysterious tool failure and silently invalidates the test.

The same trap produces **false positives**, which are worse than a crash because
they are believed. `pgrep -f org.chromium.Chromium` reports a running app when
the only match is the shell that just typed the pattern. Acting on that — refusing
a removal, or killing something — is a decision made on noise.

Use a tool that reports the *real* process table instead:

```bash
flatpak ps --columns=application            # sandboxed apps, no self-match
for p in /proc/[0-9]*; do readlink "$p/exe"; done   # authoritative exe path
```

Two reliable escapes when you must pattern-match:

- Match the exact process name instead of the full command line: `pkill -x chrome`.
- Keep the pattern out of the invoking command line entirely — put it in a
  variable read from a file, or in a separate script that takes no pattern
  argument.

**Match on the executable path, never the process name.** Every Electron and
Chromium-based app ships binaries literally named `chrome` and
`chrome_crashpad_handler` — an agent desktop app, a helper daemon, or a
renderer all match. Sorting by name conflates them with the browser and can
lead to killing or removing the wrong thing. `/proc/<pid>/exe` is the only
reliable discriminator.

Always print the "killed N processes" count and assert it equals the expected
number before continuing; a zero there means the test never actually ran.

## Reading a nonzero post-restart crash count

After a successful restart, `journalctl --user -b --since '1 min ago' | grep -c
KCrash` can return a nonzero count that looks like the fix failed. It is often
`drkonqi-coredump-launcher` **back-processing the old coredumps** from earlier
in the boot, timestamped *before* the restart. Re-scope the count to the restart
time rather than a relative window:

```bash
journalctl --user -b --since '<ActiveEnterTimestamp>' | grep -icE 'KCrash|core-dump|SIGSEGV'
coredumpctl list --since '<restart time>'    # want "No coredumps found"
```

Also watch the ordering: a probe run *before* the 25s settling sleep reports the
pre-restart crash and looks like a failure. Sleep first, then probe.

## Sudo boundary

Desktop repair usually needs root for the real fix (removing a package, editing
`/etc`). Do **not** attempt to obtain or supply a password, and do not build
tooling that prompts for one. Verify whether it is needed early:

```bash
sudo -n true && echo "passwordless" || echo "needs password"
```

**A required password is not a reason to hand the user a command to paste.**
This user expects the agent to run the job and will supply the credential
personally. **Try `pkexec` first, always** — the agent is stopped from typing
or requesting the password, not from routing it to a window the user can
reach. Leading with a one-liner for the user to paste is a premature surrender
that reads as handing the work back.

**The agent shell does not inherit the desktop session's bus.** A `pkexec`
launched from a shell with no `XDG_RUNTIME_DIR` / `DBUS_SESSION_BUS_ADDRESS`
cannot reach the polkit agent at all, so it blocks forever and **no dialog is
ever drawn**. That is indistinguishable from a command that simply hung, and
it is invisible to the user. Borrow the session environment from a live
desktop process before every `pkexec`:

```bash
PID=$(pgrep -f 'plasmashell' | head -1)
eval "$(tr '\0' '\n' < /proc/$PID/environ | sed -n 's/^\(XDG_RUNTIME_DIR\|DBUS_SESSION_BUS_ADDRESS\|DISPLAY\|WAYLAND_DISPLAY\|XDG_SESSION_TYPE\)=\(.*\)$/export \1='"'"'\2'"'"'/p')"
pkexec <command>
```

**One dialog, one command.** A user who sees a password prompt cannot see
what is being authorised, so a multi-step script wrapped in `pkexec` is a
black box: if polkit times out they watch a window do nothing and reasonably
conclude the machine is broken. Keep the privileged call to the one or two
lines that genuinely need root, and do the reading, looping and parsing
unprivileged where no dialog is required. Before issuing it, say in one line
what the user will see on screen.

Drive the prompt to a place they can actually type into, in this order:

1. **A tracked PTY session** (`terminal(background=true, pty=true)`) — the
   prompt appears in that process's own terminal. Note the limitation: a
   background PTY is still *your* session, so a user watching a foreground
   terminal pane sees nothing and the run looks hung.
2. **A GUI polkit prompt — preferred.** It renders on the user's screen, needs
   no PTY, and works even with no terminal focused:

   ```bash
   systemctl --user start plasma-polkit-agent.service   # often inactive; this is why pkexec 'hangs'
   pkexec <command>                                    # window pops up, user types
   ```

   `pkexec` silently blocks forever when no authentication agent is running —
   that is a missing agent, not a hung command. Start the agent first.

A background PTY is a poor second choice: the prompt lands in the agent's own
session, so a user watching a foreground terminal pane sees nothing and the run
looks hung — it will be reported as "it didn't work". Reach for the GUI polkit
path first and keep the one-liner only for the case where the user has already
said they will run things themselves.

Prefer `pkexec` over `sudo` for one-shot work: it authorises a single command
and needs no repeated prompts. Cache sudo once (`sudo -v`) when a loop of
commands will follow.

Complete everything possible without root first, then say plainly which part is
still open. Never type, request or accept a password in chat.

**A declined polkit dialog leaves the sudo boundary, not an obstacle inside
it.** Once the user has declined the dialog (or the agent has been told to
time out), the routes that bypass a password prompt are *out of scope* until
the user picks one. The ones that exist: membership in the `docker` group (a
root equivalent), a root-owned service, a setuid binary, a scheduled job
running as root. Listing them is honest and useful. Reaching for one because
the dialog failed converts "you said no" into "I did it another way" — and the
user cannot audit what they never saw. Offer each as a named, separate choice
alongside "I'll run the one command myself", and wait.

A tool-approval prompt is not that permission. The approval dialog covers the
command it displays, so approving a `docker run …` is consent to that command,
not standing consent to escalate whenever a later task needs root. Say what
the escalation does before running it, then re-ask next time.

See `linux-access-provisioning` for the full route ordering and the
verification ladder that follows a successful escalation.

**An unanswered prompt is a stop, not an obstacle to route around.** When a
`pkexec` dialog times out with no response, that is the user declining or
absent — not permission to retry, rephrase, or reach the same outcome by
another command. Tear down, report exactly what is still blocked and what the
user has to approve, and end the turn. A destructive action the user did not
acknowledge is worse than unfinished work: they have to discover it later and
reconstruct what changed. Re-issuing the same elevation immediately after a
timeout is the specific failure — it reads as persistence and is actually
pressure.

## Reporting

State, in this order: the root cause in one line, what was changed, the evidence
that it worked (`NRestarts=0`, correct probe output), and anything still
requiring the user's own sudo. Distinguish what you verified from what you
inferred, and name a misleading signal explicitly when you ruled one out — it
saves the next session from repeating the dead end.

## Removing packages, profiles and duplicate apps

When the fix is "remove the thing that keeps breaking things", the removal is
where the data loss hides. Two standing rules:

1. **Count what the target uniquely holds before deleting it.** A duplicate
   browser copy looks like redundancy but routinely carries sessions the
   surviving one lacks. Diff the profile stores, report the delta with counts
   per host, and let the user choose — accept re-authentication, migrate first,
   or suppress the launcher entry. `references/flatpak-profile-split.md` has
   the per-format removal matrix and the cookie-diff snippet.
2. **Back up before the irreversible step, not before the reversible one.**
   Renaming with a timestamp is safe; `rm -rf` is not. Confirm the backup
   contains the files that cannot be regenerated (`key4.db`, `cookies.sqlite`).
3. **An "extra" profile that is not running is not an empty one.** Orphaned
   trees keep live session stores for services the kept copy never had. Judge by
   row counts per host, not by "it isn't running", and read `Login Data` too —
   a profile can hold sessions with zero saved passwords, which reads as
   disposable and is not.
4. **After uninstalling, check for the leftovers in both directions.** Orphaned
   `~/.var/app/<id>` trees survive uninstall, and a *previously* removed app can
   reappear in directory listings. Reconcile package list against data
   directories both ways before declaring the system tidy.

**Always leave the profile that the user actually relies on running and
intact.** Removal proposals name the duplicates and state what the keeper holds;
the user decides.

Then verify the collapse actually happened — installed packages and launcher
entries are counted, not assumed. A per-app failure log inside a leftover
profile is not evidence of a live session; multi-megabyte `places.sqlite` is.

## Backing up sessions the user cannot afford to lose

When a user has many authenticated accounts, "restore from backup" must be
proven, not assumed. A copied profile is inert if the session key is missing:
Firefox is self-contained (`key4.db` travels with it), Chrome's key does not —
it sits in the system keyring. `references/browser-profile-backup-and-secret-storage.md`
has the per-format path table, the AES/`v10` decode recipe, and the two traps
that waste an hour: `cp -a` returning nonzero on a non-ext4 target while the
data is fine (verify by row count, not exit code), and a kwallet handle that
dies with the call that opened it, so an empty read is not evidence the key is
absent.

Classify each format in the report as **proven** (decrypted a value), **safe**
(key material backed up, platform unchanged) or **unverified**. Never report
"backed up" as "restorable".

## Support files

### References

- `references/plasma-repair-runbook.md` — **start here on this host**: the
  five-second health check, what counts as broken vs healthy, the defence that
  is already installed and must not be re-created, and the pitfalls that fired
  today.
- `references/bundled-library-cache-incompatibility.md` — the recurring deep
  case: a newer bundled fontconfig corrupts the shared `~/.cache/fontconfig`,
  SEGV in text shaping. Header-byte detector (offset 4), measured writer
  table for this machine, the corrected conclusion that flatpak apps cannot
  reach the home cache, and why enforcement beats attribution.
- `references/flatpak-profile-split.md` — "my logins are gone" is **not** data
  loss: flatpak splits app data across `config/` and `cache/`, and a
  post-crash auto-created profile can win `Default=1` over the real one.
  Triage by counting `cookies.sqlite`/`logins.json`/`key4.db`, back up first,
  verify the launch took the intended profile.
- `references/browser-profile-backup-and-secret-storage.md` — backing up
  authenticated profiles so a loss costs minutes, not an afternoon: per-format
  paths, which key each format needs, the `v10` AES decode proof, verifying a
  copy by row count when `cp` reports symlink errors, and reading a keyring
  whose handle does not outlive the call that opened it.
- `references/linux-chromium-cdp-setup.md` — headless Chromium for agents on
  this box: snap install with a correct completion check, the **mandatory**
  `$HOME/snap/chromium/common/...` profile path, port 9222 launch flags, and
  why a page must be polled for `readyState` before reading.

### Scripts

- `scripts/plasma-fc-guard` — the installed repair daemon: detects the symlink
  corruption, purges + rebuilds + relocks the cache, re-asserts the lock on
  every healthy run, and revives plasmashell. Runs from
  `plasma-fc-guard.service`/`.timer` (systemd --user). Fastest health probe:
  `plasma-fc-guard --status`.
- `scripts/desktop-triage.sh` — read-only first-pass probe: live DE processes,
  unit status, recent crash stacks, coredump inventory, font resolution sanity.
- `scripts/cdp_probe.py` — end-to-end proof a fresh Chromium install is usable
  by agents: port answers, target created, page loaded, text read back, target
  closed. Exit 0 = usable.
