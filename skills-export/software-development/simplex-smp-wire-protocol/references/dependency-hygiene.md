# Dependency hygiene for smp-rs

Standing rule for every dependency change in this crate.

## Gate (run before merging any Cargo.toml / Cargo.lock change)

```bash
cargo tree -i <new-crate>       # who pulls it in, and which versions
cargo audit                      # vulnerabilities vs allowlisted warnings
cargo audit --no-default-features  # optional features can add their own tree
```

A dependency is acceptable only if:
1. it introduces no NEW advisory (not in `audit.toml`);
2. it can be updated upstream when an advisory appears.

If a dependency's ONLY release pins a vulnerable transitive, the dependency must be
REPLACED — not pinned forever and not worked around. A crypto crate with no fixed
release is permanent advisory debt.

## Worked case: cx448 -> RustCrypto x448

`cx448` 0.1.1 pins `crypto-bigint ^0.5.5`, affected by RUSTSEC-2026-0387
(secret-dependent branches in constant-time arithmetic: subtraction, zero counting,
division, Montgomery multiplication, `UintRef` equality, `BoxedMontyForm::invert`;
fixed in crypto-bigint >= 0.7.6). cx448 has no release carrying the fix.

Replacement: RustCrypto `x448 = { version = "=0.14.0-pre.12", features = ["static_secrets"] }`
→ crypto-bigint 0.7.11. The public API of `src/x448.rs` stayed unchanged; the
OpenSSL golden vector still matches byte-for-byte, which is what proves the
scalar/point convention did not shift. Details in `references/agent-envelope.md`.

## Advisory allowlist

Keep the allowlist in a committed `audit.toml` so "0 vulnerabilities" has an artifact:

```toml
[advisories]
ignore = ["RUSTSEC-...."]
```

Only "unmaintained" advisories without a fixed upgrade belong there, each with a
comment naming the crate and why it cannot be dropped (e.g. the SimpleX wire format
mandates NaCl crypto_box, so `xsalsa20poly1305` stays). Any new advisory — including
vulnerabilities — must still fail the audit job.

## Cargo.lock is part of the contract

The lock file must be committed and kept in sync: CI builds with `--locked`, so a
dependency change that was not regenerated locally fails the runner with
"cannot update the lock file ... because --locked was passed". Regenerate locally
and commit the lock together with the manifest.
