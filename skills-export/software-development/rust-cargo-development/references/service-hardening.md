# Service hardening — secrets, deploy artifacts, process isolation

Audit-fix patterns for always-on services. Each rule states the mechanism, so it survives a rewrite.

## Secrets

- **HTTP client errors embed the request URL — strip it before formatting.** reqwest's error Display includes the full URL, so a secret carried in the URL path (bot tokens are) leaks into any error text on a failed call. Map errors with `.without_url()` and keep a regression test that forces the error on a closed port and asserts the secret string is absent from the message.
  *Why:* the URL is part of the error's Display impl — formatting the raw error is the leak.
- **Create secret-bearing files with mode 0o600 at open time** (`OpenOptionsExt::mode(0o600)`), never write-then-chmod; re-check the mode on read and warn on mismatch.
  *Why:* default-umask files are 0o644 and chmod-after leaves a world-readable window; mode-at-open closes it atomically with creation.
- **Never fall back silently on a config parse failure** — warn naming the config KEY (never the value) and the default being used.
  *Why:* values can themselves be sensitive, and a silent default hides misconfiguration until it becomes an incident.
- **Migrating a secret OUT of a plaintext store field is two-phase and ends in deletion.** Phase 1: build the encrypted target from the plaintext, roundtrip-verify it, write a migration marker, keep the plaintext. Phase 2 (next start): verify the unlock credential against the target, confirm the identity matches, then zero-overwrite the plaintext and delete the store key; from then on load only from the target. If the unlock credential is missing, stay in legacy mode and warn that migration is pending — never delete the plaintext before the encrypted copy is proven readable.
  *Why:* deleting before the target is proven readable turns any vault bug into permanent key loss; the marker keeps the migration idempotent across crashes.

## Generated unit files

- **Interpolated values in generated systemd units are an injection surface.** Reject control characters, escape `\ " % $`, restrict env-var names to `[A-Za-z_][A-Za-z0-9_]*`, emit only a whitelisted directive set plus hardening options, and property-test the generator with fuzzed inputs (re-parse or `systemd-analyze verify` the output).
  *Why:* `%` and `$` are systemd specifiers — a crafted value can inject new directives, e.g. a different `ExecStart`.

## Paths

- **One env-overridable path resolver per app; no hardcoded home paths in code, units, .desktop files, or scripts** (units use `%h` / XDG specifiers). Acceptance check before shipping: `git grep <owner-username>` over the repo returns nothing.
  *Why:* a hardcoded `/home/<user>` breaks for every other account and leaks the owner's name into distributed artifacts.

## Toolchain and service control

- **Pin the exact toolchain** (`rust-toolchain.toml` channel = version number, not `stable`) while audit findings must be reproducible.
  *Why:* lint sets and std behavior drift across releases; `stable` moves underneath the audit.
- **Abstract service control behind a trait** (`ProcessBackend`: `SystemdBackend` in prod, spawn-with-kill-on-drop in tests); anything that must exercise the real installed unit gets `#[ignore]` and runs in CI instead. Guard integration tests by failing fast when the target port is already bound. If the unit IS installed, restart via `systemctl --user restart <unit>`, not kill+spawn — restart re-reads the unit file.
  *Why:* a test that calls real `systemctl` mutates the developer's live service; a stray process on the test port makes assertions read the wrong process; kill+spawn keeps running the OLD unit definition and hides unit-file bugs.
- **Blocking sync IO inside async code goes through `spawn_blocking`; persist small state files as tmp-write + rename, mode 0o600 when sensitive.**
  *Why:* a blocking call on a tokio worker stalls every task on that thread; rename is atomic on POSIX, so a crash mid-write never leaves a truncated state file.
