---
name: rust-cargo-development
description: Use when developing Rust crates in a cargo workspace.
version: "1.0.0"
author: "Hermes Agent"
license: "MIT"
metadata:
  hermes:
    tags: ["rust", "cargo", "workspace", "feature-gate", "clippy"]
    related_skills: []
---

# Rust cargo workspace development

## When to Use

Use when writing, testing, or verifying Rust crates in this cargo workspace — adding dependencies, feature-gating optional heavy crates, implementing behind `#[cfg(feature = "...")]` gates, or running the cargo build/test/clippy sequence before committing.

Always-on rules for writing, testing, and verifying Rust crates in this workspace.

## Procedure

1. **Add a dependency to the workspace.**
   - Edit `Cargo.toml` at the workspace root: add the crate under `[dependencies]` with its version.
   - Edit the consuming crate's `Cargo.toml`: reference it as `{ workspace = true }`.
   - Version must match the actual crate on crates.io (e.g., `arti-client` is `0.47`, not `1`).

2. **Feature-gate an optional heavy dependency.**
   - In the consuming crate's `Cargo.toml` (NOT the workspace root — optional deps are forbidden there):
     ```toml
     [features]
     default = []
     tor = ["dep:arti-client"]
     
     [dependencies]
     arti-client = { version = "0.47", optional = true }
     ```
   - Gate code with `#[cfg(feature = "tor")]` / `#[cfg(not(feature = "tor"))]`.
   - Provide a non-Tor stub so the crate compiles without the feature.

3. **Implement behind cfg gates.**
   - Keep the gated module small: one session type, one constructor, one error path.
   - The stub returns an error when the feature is missing.

4. **Verify with the full sequence.**
   - `export PATH="$HOME/build/bin:$PATH"`
   - `cargo build --workspace`
   - `cargo test --workspace`
   - `cargo clippy --workspace --all-targets -- -D warnings`
   - All three must pass before committing.

5. **Commit.**
   - `git add -A && git commit -q -m "feat(phaseN): <description>"`

## Pitfalls

- **Optional dependencies cannot be declared in workspace Cargo.toml.** Workspace `[dependencies]` cannot mark a crate `optional = true`. Declare optional deps only in the individual crate's `Cargo.toml`, then reference `{ workspace = true }` with the feature flag separate.
  *Why:* Cargo forbids optional workspace dependencies; they must be crate-local.

- **`#[expect(dead_code)]` fails when the lint is fulfilled.** If an item is used anywhere (including tests), `#[expect(dead_code)]` produces `unfulfilled_lint_expectations` under `-D warnings`. Use `#[allow(dead_code)]` instead for interim APIs used only in tests.
  *Why:* `expect` asserts the lint will fire; if the item is used, the assertion is wrong.

- **`std::io::Error::new(ErrorKind::Other, ...)` is clippy-flagged on rustc 1.99.** Use `std::io::Error::other(...)` instead.
  *Why:* Clippy's style lint prefers the `Error::other` constructor.

- **x25519-dalek v3 API is unstable; prefer curve25519-dalek.** For X25519 DH, use `curve25519_dalek::MontgomeryPoint::mul_clamped(secret)` rather than `x25519_dalek::StaticSecret::diffie_hellman`.
  *Why:* x25519-dalek v3 restructured its public API; curve25519-dalek's MontgomeryPoint is stable and already in the dependency tree.

- **redb `TableDefinition` key type must match exactly.** Use `TableDefinition<[u8; 32], &[u8]>` with key `[u8; 32]`, not `&[u8]`.
  *Why:* `Table::insert` and `ReadOnlyTable::get` require `Borrow<K::SelfType>`, and `[u8; 32]` does not implement `Borrow<&[u8]>` (it implements `Borrow<[u8]>`).

- **clippy treats unused pub items in test-only modules as errors.** With `-D warnings`, `dead_code` fires on pub structs/functions only referenced by tests. Add `#[allow(dead_code)]` to interim APIs that exist for future phases.
  *Why:* Clippy's dead-code analysis does not count test-only usage for bin crates.

## Verification sequence (always run all three)

```bash
export PATH="$HOME/build/bin:$PATH"
cargo build --workspace
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
```

Exit only when all three report clean.

---

*Class-level skill. Covers: cargo workspace setup, feature-gating optional deps, clippy -D warnings compliance, redb storage, X25519 DH via curve25519-dalek.*