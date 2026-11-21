# Publishing a Rust crate to crates.io — metadata, verification, CI

## Required `[package]` metadata

```toml
[package]
name = "<crate>"
version = "0.99.1"
edition = "2021"
rust-version = "1.87"          # in [package], NOT [lib]
license = "MIT"
description = "One or two sentences, no marketing adjectives."
readme = "README.md"
repository = "https://github.com/<owner>/<repo>"
homepage = "https://github.com/<owner>/<repo>"
documentation = "https://docs.rs/<crate>"
keywords = ["kw1", "kw2", "kw3"]              # max 5
categories = ["network-programming", "cryptography"]  # max 5
exclude = ["simplexmq/", "spec/", "docs/", "scripts/", ".github/"]
```

- `rust-version` under `[lib]` is **silently ignored** (cargo warns `unused manifest key`) — crates.io then
  records no MSRV.
- `keywords` / `categories` have a hard limit of 5 each; excess values are a hard error, not a warning.
- `exclude` keeps vendored reference trees, spec dumps and scripts out of the published tarball.

## MSRV — derive it, don't guess it

The MSRV must be the highest version the code actually needs, including the constructs a linter rewrote you
into:

- `u32::is_multiple_of(n)` stabilized in **1.87** — clippy's `manual_is_multiple_of` lint rewrites
  `x % n != 0` into it, so accepting that suggestion silently raises the floor.
- Check with the compiler, not with memory: `cargo +<old-toolchain> check` against the candidate version.

## Verification sequence (run before every publish and in CI)

```bash
# 1. metadata sanity + what the tarball will contain
cargo package --allow-dirty --no-verify --list > package-list.txt
! grep -q '^simplexmq/' package-list.txt      # assert each excluded tree is gone
! grep -q '^spec/'       package-list.txt

# 2. the real gate: compiles the PACKAGED crate (with the excludes applied)
cargo package --allow-dirty
```

`cargo package` runs a verification build of the packaged crate — that is what catches a source file that only
existed because of an untracked local path. `--no-verify` skips it and is only useful for the `--list` step.

## CI matrix for a published crate

```yaml
jobs:
  test:          # matrix: default | <feature> | <other-feature>
  no-default-features:   # cargo check --no-default-features  (mobile / NDK path)
  strict:        # the strict-transport suite under its env gate
  audit:         # rustsec/audit-check@v2 — blocking
  fuzz:          # the in-repo mutation harness (no nightly needed)
  package:       # cargo package --allow-dirty --no-verify --list + content assertions
```

Rules the matrix must satisfy:

- **Lint every feature config, not just the default build.** A `[[bin]]` with `required-features` is *skipped*
  in the default build, so its warnings only appear under its own feature — a default-only clippy run looks
  green while the probe bins are full of warnings.
- **Fuzz job:** if `cargo-fuzz` / `libfuzzer-sys` is not available in the environment, run the in-repo
  deterministic seeded mutation harness instead (it needs no nightly) and record coverage-guided fuzzing as
  still-open rather than implying it is covered.
- **Audit job must be blocking** (`rustsec/audit-check` with the repo token), not a scheduled advisory check.
- **Package job must assert the excludes**, so a future `include`/`exclude` edit cannot silently ship the
  vendored reference tree.
