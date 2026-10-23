---
name: linux-access-provisioning
description: "Use when granting an account or SSH access on a Linux host."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [linux, users, sudo, ssh, provisioning, docker, pkexec, access]
    related_skills: [linux-desktop-session-repair, unattended-service-operations, px-node-operations]
---

# Linux Access Provisioning

Granting an account on a host and proving it works: create the user, put it in
the right groups, set a password, stand up remote access. The work is mostly
*verification*, because the commands are trivial and the failure modes are all
in the privilege boundary and in stopping one step too early.

## When to use

The user asks for an account on a host: a service user, an admin login, a node
identity that will connect on its own, or remote (SSH) access that does not
exist yet. Also use it when a previously created account turns out to be
unusable — an empty shadow entry, a missing sudo group, or a forced password
change on first login are all recoverable here rather than by rebuilding the
host.

If the task is repairing a broken desktop rather than granting access, use
`linux-desktop-session-repair`; the sudo boundary it documents applies equally
here.

## Core rule

**An account is provisioned when it is verified from the outside, not when the
command exits 0.** `useradd` returning success proves nothing about the shadow
entry, the groups, or the shell. Run the verification ladder before reporting
the account as usable.

Second rule, and it governs everything below: **never obtain privilege without
the user's explicit go-ahead for the specific route you are taking.** There is
always a route that bypasses the password prompt (see §2) and using it silently
converts an authorised action into an unauthorised one.

## 1. Preflight before writing anything

Four independent questions, each with its own answer. Checking one does not
answer the others, and guessing the target host is how work lands on the wrong
machine.

```bash
id <user>                         # does it already exist?
getent group sudo                 # who is in the sudo group
sudo -n true && echo pwless || echo "needs password"
systemctl is-active ssh; systemctl is-enabled ssh   # may be not-found: no server
ss -tlnp | grep -E ':22\b' || echo "nothing listening on :22"
```

`sshd` being absent is a normal state, not a fault — the package may simply
never have been installed. Report it as "not installed, and here is the
install/enable command" instead of treating it as something to fix silently.
If the user said they will handle the remote-access part themselves, create the
account and stop; do not widen the scope to the server.

## 2. Routes to root, in the order to try them

1. **`sudo`** when it works non-interactively (`sudo -n true`). Try this first
   even when you think you know the answer.
2. **`pkexec`** with the desktop session's environment borrowed, so a dialog is
   actually reachable. See `linux-desktop-session-repair` § *Sudo boundary* for
   the environment-borrowing recipe and why an unanswered dialog is a stop, not
   a retry.
3. **Membership in the `docker` group** — a real root equivalent, and the only
   route that works when sudo needs a password and no polkit agent answers.

The container path that does not require the host to have any root tooling:

```bash
docker run --rm -v /:/host alpine:3 chroot /host /bin/sh -c '<host command>'
```

A plain bind mount plus `chroot` needs no image built for the task and no
`--privileged`; reserve `--privileged` for operations that genuinely require
device access.

**Gate this route on an explicit ask.** Running `docker` as a stand-in for
`sudo` bypasses the password prompt that the user's system deliberately
interposes. Present it as one named option among alternatives — including "I'll
run this one command myself" — and let the user choose. Approving a docker
command in the tool-approval prompt is not the same as approving root
escalation in general; say in words what the escalation does before running it.

## 3. Pitfalls on the privileged command itself

- **Give `pkexec` an absolute path.** It runs with a minimal `PATH`, so
  `pkexec useradd` and `pkexec /usr/bin/useradd` both fail with
  `Error accessing ...: No such file or directory`, which reads like a missing
  package. The real locations on a current Debian/Ubuntu are `/usr/sbin/useradd`
  and `/usr/sbin/usermod`. Resolve the path (`command -v useradd`) before the
  call, not after the timeout.
- **Keep the privileged call to the one or two lines that need root.** Anything
  looping, parsing or deciding goes unprivileged. A multi-step script behind a
  password dialog is a black box: if it fails the user cannot tell how far it got.
- **Do not hardcode a password into a script left on disk.** Take it from the
  environment or an interactive prompt; `scripts/create-service-account.sh` does.
  A password passed as an argv is visible in `ps` for the life of the command.
- **Make the account script idempotent** (`id ... || useradd`). A second run
  must reset the password and groups without erroring.

## 4. Verification ladder

Run all of these; report the actual output, not the exit code.

```bash
id <user>                                   # uid + every group
getent passwd <user>                        # shell and home
ls -ld /home/<user>                         # home exists, owned correctly
grep '^<user>:' /etc/shadow | cut -d: -f1,2 # a hash exists at all
chage -l <user>                             # password set, no forced change
```

A wrong-path password (`useradd` without `chpasswd`) leaves the shadow entry
empty or `!`, which still looks like a successful creation from `id` alone. An
empty `chage -l` for a user that was "just created" means no password was set.

Set the age field explicitly when an automated account must log in without a
human resetting it on first use — otherwise the account is created and
unreachable in the same step.

## 5. Passwords shared in chat are spent

A password that arrived through a chat, a ticket or a log is compromised by
having been written down. Provision the account so it works, then say plainly
that the shared secret should be rotated, and offer key-based authentication as
the destination — for any account whose stated purpose is to log in
unattended, a key is the correct end state, not a nicety.

## 6. Report shape

State the account's identity, the groups it holds, and how the password was
verified. Name the escalation route that was used. List what is still missing
for the user's stated goal (e.g. "no sshd on this host; install command is
yours") separately from what was completed, so nothing outstanding reads as
done.

## Support files

- `scripts/create-service-account.sh` — idempotent account creation (home,
  password via env or prompt, supplementary groups, no forced password change).
  Prints the verification ladder's first two checks. Run it through whichever
  root route the user approved: `sudo bash …`, `pkexec bash …`, or
  `docker run -v /:/host … chroot /host /bin/bash /home/<me>/…`.