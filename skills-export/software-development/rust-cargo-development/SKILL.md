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
   - `cargo build --features tor` (when Tor support is added)
   - `cargo build -p nexxus-wasm` (when wasm crate changes)
   - `cargo test --workspace` — golden vector fixtures under `crates/nexxus-core/tests/fixtures/` (01–05 plus `wire_ping_v2.hex`) must all pass
   - `cargo clippy --workspace --all-targets -- -D warnings`
   - All must pass before committing.

   **Two-daemon e2e test pattern.** When testing P2P over real TCP:
     - Poll `TcpListener::local_addr()` / `bound_addr()` before connecting — the OS assigns the real port only after `bind()` completes; a `:0` listen addr never reaches a peer.
     - `put_chunk` is synchronous — do not `.await` it.
     - Use `hex_encode(&array)` → pass the array directly (`hex_encode(array)`); `&[u8; 32]` triggers `needless_borrows_for_generic_args`.

5. **Commit and push.**
   - `git add -A && git commit -q -m "feat(phaseN): <description>"`
   - `git pull --rebase origin main && git push origin main`
   - Rebase conflicts on non-Rust files (`.gitignore`, `package.json`, `bun.lock`, `.deb`): take the remote version, `rm` any deleted files still in the tree, then `GIT_EDITOR=true git rebase --continue`

## Pitfalls

### Module editing

- **`write_file` overwrites an existing file completely.** Before editing a file you did not just create, `read_file` it first so `mod` declarations and existing imports are not lost.
  *Why:* `write_file` replaces the entire file body; `mod net; mod storage; mod tor;` disappears if not re-added.

- **`#[allow(unused_imports)]` must be on the same line as the import in clippy 1.99.** A separate `#[allow(unused_imports)]` line above a `use` statement does not suppress the lint.
  *Why:* Clippy 1.99 matches `#[allow]` attributes to the immediately following item only when they share a line.

- **`clippy::unused_imports` is not a valid lint in rustc 1.99.** `#![allow(clippy::unused_imports)]` produces an `unknown lint` error.
  *Why:* The lint is `unused_imports`, not namespaced under `clippy::` in this toolchain version.

### Dead code across bin and test targets

- **Use full path qualification instead of imports for items only reachable from `main.rs`.** `use crate::net::routing::RoutingTable;` triggers `unused import` under `-D warnings` when clippy analyzes the test target and finds no test usage.
  *Why:* Clippy's dead-code analysis does not count binary-target-only usage for the test compilation unit.

- **Module-level `#![allow(dead_code)]` covers interim public APIs used only in `main.rs`.** Item-level `#[allow(dead_code)]` on the struct does not protect its methods or associated imports from the test-target lint pass.
  *Why:* The test target compiles the binary crate's lib surface; unused pub items and their imports fire `dead_code` there.

- **`hex_encode(&array)` is a needless borrow — pass the array directly.** `clippy::needless_borrows_for_generic_args` fires on `hex_encode(&our_id.0)`.
  *Why:* `hex_encode` takes `AsRef<[u8]>`, and `[u8; 32]` implements it directly; `&[u8; 32]` is redundant.

### Network / P2P specifics

- **Kademlia bucket index max is 255, not 256.** XOR distance over 256-bit IDs has MSB at bit 255; clamp to 255.
  *Why:* Bucket index = bit position of most significant differing bit; valid range is `0..=255`.

### Tor / arti-client integration (feature-gated)

- **`tor_rtcompat::PreferredRuntime` is an enum, not `TokioRuntime`.** Declaring `type TorClientType = tor_rtcompat::TokioRuntime` under `#[cfg(feature = "tor")]` fails — `PreferredRuntime` is the abstracted type this workspace uses.
  *Why:* `arti-client 0.47` exposes `PreferredRuntime` as its runtime abstraction; concrete `TokioRuntime` is a different type and does not unify.

- **`TorClient` is generic over its runtime.** `Arc<TorClient<PreferredRuntime>>` mismatches the return of `create_bootstrapped` when the concrete type is inferred differently; alias the whole `TorClient<...>` behind the `#[cfg(feature = "tor")]` gate.
  *Why:* `create_bootstrapped` returns `TorClient<PreferredRuntime>`; `Arc` over a differently-parametrized `TorClient` is a distinct type.

- **`connect_onion` returns `arti_client::DataStream`, not `tor_proto::client::stream::DataStream`.** Do not import the `tor_proto` stream type for the onion-connect return.
  *Why:* The crate re-exports its own stream type; mixing crates' stream types fails type equality.

- **Gate every Tor-only item under `#[cfg(feature = "tor")]`**, including `use std::sync::Arc`, type aliases, and `impl` blocks. The non-Tor build must compile without them.
  *Why:* Clippy's dead-code and unused-import analysis runs on all targets; ungated Tor-only imports fire `unused_imports` and `dead_code` under `-D warnings`.

- **Optional dependencies and `dep:` feature refs live only in the consuming crate's `Cargo.toml`, never the workspace root.** Workspace `[dependencies]` cannot mark a crate `optional = true`. Declare `dep:arti-client` and `dep:tor-rtcompat` in the crate's own `[features]`, then reference `{ workspace = true }` in `[dependencies]`.
  *Why:* Cargo forbids optional workspace dependencies; they must be crate-local.

- **Use `curve25519-dalek` for X25519 DH, not `x25519-dalek` v3.** `MontgomeryPoint::mul_clamped(secret)` is stable; x25519-dalek v3 restructured its public API.
  *Why:* curve25519-dalek is already in the dependency tree and its MontgomeryPoint API is stable across versions.

### Golden vector test fixtures

- **Fixtures live under `crates/nexxus-core/tests/fixtures/`** — `01_bip39_seed.json`, `02_tor_v3_onion.json`, `03_reed_solomon_gf256.json`, `04_merkle_tree.json`, `05_chacha20_poly1305.json`, plus `wire_ping_v2.hex`.
  *Why:* These are the project's test vectors for the migrated TS→Rust functionality; every build must pass them.

- **Do not include credentials, tokens, or keys in any document.** Replace all such values with `[REDACTED]`.
  *Why:* Project-wide standing rule — credential values must never appear in reports, skills, or summaries.

### Git rebase push workflow

- **Always `git pull --rebase origin main` before pushing.** The remote may have diverged; rebasing keeps a linear history on `origin/main`.
  *Why:* Direct push on a diverged branch is rejected; rebase reapplies local commits on top of remote `main`.

- **On conflict with non-Rust files (`.gitignore`, `package.json`, `bun.lock`, `.deb`), take `theirs`, delete leftover files, and continue.** `git checkout --theirs <file>` then `rm` deleted-still-present paths, then `GIT_EDITOR=true git rebase --continue`.
  *Why:* Non-source files have no semantic merge value; taking the remote version and clearing ghost deletions unblocks the rebase without losing Rust changes.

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