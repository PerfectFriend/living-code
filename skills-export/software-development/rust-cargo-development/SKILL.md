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

### Build directory isolation

- **Give every Rust project its own `CARGO_TARGET_DIR`.** Two projects sharing one target directory lose each other's binaries: a `cargo clean` or a full rebuild in one wipes the other's `release/` output, and the survivor fails at runtime with «No such file or directory» instead of a compile error.
  *Why:* cargo owns the whole target directory and has no notion of which project wrote which artifact, so cleaning or recreating it removes foreign binaries too.

- **Export per-project variables from the shared toolchain env instead of one global target.** Keep the generic `CARGO_TARGET_DIR` only as a default and add explicit ones (`CARGO_TARGET_DIR_<PROJECT>`), then set `CARGO_TARGET_DIR` per project inside that project's build/launch scripts.
  *Why:* a single exported default silently points every project at the same directory; explicit per-project variables make the isolation visible and overridable.

- **Every hardcoded binary path must match the project's own target dir** — launcher scripts, systemd `ExecStart=`, desktop `Exec=`, and Rust constants that spawn the binary. After moving a project to its own target dir, grep the repo for the old path and fix every hit; copy the already-built binary into the new directory so the app still starts before the next full rebuild.
  *Why:* a stale path fails silently at runtime (the service starts, the daemon never comes up) instead of failing at build time.

- **A "two projects are mixed up" report is usually a shared build cache, not shared source.** Check source roots first (each project keeps its own tree), then compare build/output paths, unit names, desktop-entry names and data dirs before touching code.
  *Why:* identical build caches and identical icon-theme names produce exactly the symptoms of mixed-up projects — foreign icons, vanished binaries — while the sources are perfectly separate.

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

- **Module-level `#![allow(dead_code)]` covers interim public APIs used only in `main.rs` — but for this owner it is a red flag, not a resting state.** The standing requirement is that stubs become live code: wire the item into a real call path, gate test-only helpers with `#[cfg(test)]`, or delete it. Never leave `#[allow(dead_code)]` as the final state of a phase; the phase is done when the grep for it comes back empty (or every hit is justified in the report). Item-level `#[allow(dead_code)]` on the struct does not protect its methods or associated imports from the test-target lint pass.
  *Why:* The test target compiles the binary crate's lib surface as a separate unit; unused pub items and their imports fire `dead_code` there even when the bin target is clean, so suppressions have to be module-level — and silencing a lint is not the same as making the code reachable.

- **`hex_encode(&array)` is a needless borrow — pass the array directly.** `clippy::needless_borrows_for_generic_args` fires on `hex_encode(&our_id.0)`.
  *Why:* `hex_encode` takes `AsRef<[u8]>`, and `[u8; 32]` implements it directly; `&[u8; 32]` is redundant.

### Network / P2P specifics

- **Kademlia bucket index max is 255, not 256.** XOR distance over 256-bit IDs has MSB at bit 255; clamp to 255.
  *Why:* Bucket index = bit position of most significant differing bit; valid range is `0..=255`.

- **Signed-frame connections are announce-first: the first frame on a connection must be a self-signed NodeAnnounce carrying the Ed25519 pubkey inside its payload; verify every later frame against that bound key.** Reject frames from unannounced peers with one error code, bad signatures with another, and close the connection on a bad signature.
  *Why:* there is nothing to verify against before a key is bound; self-signing the announce binds the pubkey to the very first frame, so a stolen pubkey alone is useless without the announce's signature.

### Async runtime and test invocation

- **Use `Mutex::try_lock()` in async code, never `blocking_lock()`** — the latter panics inside a tokio runtime. Pattern-match `Ok(guard)` and read the inner value via `*guard`.
  *Why:* tokio's `Mutex` forbids blocking the runtime thread; `try_lock` returns `TryLockError` on contention instead of parking.

- **`cargo test` accepts exactly one test-name filter.** `cargo test -p crate name_a name_b` is a CLI usage error, not a run; pass a single substring that matches the target tests (e.g. `cargo test -p nexxus-node is_rejected`).
  *Why:* libtest takes one FILTER positional after `--`; extra positionals are rejected before any test runs.

### Tor / arti-client integration (feature-gated)

- **`tor_rtcompat::PreferredRuntime` is an enum, not `TokioRuntime`.** Declaring `type TorClientType = tor_rtcompat::TokioRuntime` under `#[cfg(feature = "tor")]` fails — `PreferredRuntime` is the abstracted type this workspace uses.
  *Why:* `arti-client 0.47` exposes `PreferredRuntime` as its runtime abstraction; concrete `TokioRuntime` is a different type and does not unify.

- **`TorClient` is generic over its runtime.** `Arc<TorClient<PreferredRuntime>>` mismatches the return of `create_bootstrapped` when the concrete type is inferred differently; alias the whole `TorClient<...>` behind the `#[cfg(feature = "tor")]` gate.
  *Why:* `create_bootstrapped` returns `TorClient<PreferredRuntime>`; `Arc` over a differently-parametrized `TorClient` is a distinct type.

- **`connect_onion` returns `arti_client::DataStream`, not `tor_proto::client::stream::DataStream`.** Do not import the `tor_proto` stream type for the onion-connect return.
  *Why:* The crate re-exports its own stream type; mixing crates' stream types fails type equality.

- **Gate every Tor-only item under `#[cfg(feature = "tor")]`, including `use std::sync::Arc`, type aliases, and `impl` blocks.** The non-Tor build must compile without them.
  *Why:* Clippy's dead-code and unused-import analysis runs on all targets; ungated Tor-only imports fire `unused_imports` and `dead_code` under `-D warnings`.

- **arti-client 0.47 needs `features = ["experimental-api", "keymgr"]`**, and `tor-cell` + `safelog` must be enabled as direct optional deps (`dep:tor-cell`, `dep:safelog`).
  *Why:* the onion-service API and key management live behind those cargo features, and `tor_cell`/`safelog` types appear in public signatures across crate boundaries — undeclared transitive crates fail the build with unresolved-crate errors.

- **`TorClientConfig` in 0.47 has no `state_dir`/`cache_dir` setters — build it with `TorClientConfigBuilder::from_directories(state_dir, cache_dir).build()?`** and pass to `TorClient::create_bootstrapped(config)`.
  *Why:* directory configuration moved into the builder; the old setter pair no longer exists.

- **Publish an onion v3 with `client.launch_onion_service(cfg).await?`, not `create_onion_service(...)`.** `launch_` returns the running handle; drive rendezvous servicing in a spawned task via the service's `hs_circ_pool.handle_rend_requests(...)`, and answer incoming `StreamRequest`s with `req.accept(Connected::new_empty()).await?`. The service config builder is `tor_hsservice::config::OnionServiceConfigBuilder::default().nickname(HsNickname::from_str(...)?).build()?`.
  *Why:* without `handle_rend_requests` the HS circuit is built (logs show `IPT ... success`) but no rendezvous is ever serviced, so remote dials connect the intro circuit and then hang forever on the application stream.

- **Render the v3 address unredacted: `safelog::DisplayRedacted::display_unredacted(&hs_id).to_string()` + `".onion"`.** `HsId`'s own `Display` is deliberately redacted.
  *Why:* printing `HsId` directly yields a masked placeholder, not the dialable address.

- **Dial an onion with `client.connect("<addr>.onion:<port>").await?` returning `arti_client::DataStream`**, which implements tokio `AsyncRead + AsyncWrite + Unpin + Send` — unify frame IO over a generic `S: AsyncRead + AsyncWrite + Unpin + Send` so the same P2P handshake code runs over TCP and onion streams.
  *Why:* per-stream-type copies of the frame code drift; one generic bound covers both transports.

- **Verify onion bring-up layer by layer with `RUST_LOG=warn,arti_client=info,tor_hsservice=debug,tor_hsclient=debug`** (init via `tracing_subscriber::fmt` with `EnvFilter`): bootstrap → descriptor upload (HSDir) → HS circuit/IPT → rendezvous → BEGIN/CONNECTED.
  *Why:* each layer logs under its own target, so the last log line localizes which stage is stuck; "IPT success then silence" always means the service side is not servicing rendezvous.

- See `references/arti-0.47-api.md` for the full call sequence and layer log map.

- **Optional dependencies and `dep:` feature refs live only in the consuming crate's `Cargo.toml`, never the workspace root.** Workspace `[dependencies]` cannot mark a crate `optional = true`. Declare `dep:arti-client` and `dep:tor-rtcompat` in the crate's own `[features]`, then reference `{ workspace = true }` in `[dependencies]`.
  *Why:* Cargo forbids optional workspace dependencies; they must be crate-local.

### Curve25519 / X25519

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

## Async traits and trait objects

### Box<dyn Trait> with async methods

- **Async fn in traits makes the trait not object-safe.** `Box<dyn AIProvider>` cannot be used when the trait has async methods — the compiler rejects `dyn Trait` because async methods return `impl Future` which is not object-safe in stable Rust.
  *Fix:* Use an enum wrapper (e.g., `AnyProvider`) with one variant per concrete implementation, and implement the trait for the enum by delegating to each variant. Do not try `Box<dyn AIProvider + Send + Sync>`.

### tokio::sync::RwLock

- **`tokio::sync::RwLock::read()`/`write()` return `Result<Guard, Error>`** — use `.await`, not `.unwrap()`. Unlike `std::sync::RwLock`, the async variant returns a future resolving to a `Result`.

## thiserror formatting

- **`Option` types don't implement `Display` in `thiserror` `#[error]` templates.** `{status}` where `status: Option<u16>` fails to compile.
  *Why:* `thiserror`'s `Display` impl only works on types implementing `Display`; `Option<T>` doesn't unless unwrapped or formatted with `{:?}`.
  *Fix:* Change the field to `Option<String>` or use `{status:?}` in the format string.

## rusqlite specifics

### query_map return type

- **`rusqlite::Statement::query_map()` returns `Result<MappedRows>`** — not an iterator directly. Use `.map(|row| row.unwrap()).collect::<Vec<_>>()` or `.into_iter()` before `.collect()`.
  *Why:* `MappedRows` implements `Iterator` only after being extracted from the `Result`.

### Connection::close

- **`rusqlite::Connection::close()` returns `Result<Connection, Connection>`** — the error variant is the connection itself. Use `map_err(|_e| ...)` without trying to format `e`.
  *Why:* `close()` consumes the connection and returns it back on error; the error type is `Connection`, not a string-formattable error.

## Macro and borrow pitfalls

### error! macro in map_err

- **`error!()` macro returns `()`** — cannot be used as the closure body in `.map_err(|e| error!(...))?` because `()` doesn't implement `Try`/`From`.
  *Fix:* Wrap in a block: `{ error!(...); AIError::Database(e.to_string()) }`.

### Borrow of moved value

- **Clone struct fields before passing the struct to a consuming function.** If you need `request.model` after passing `request` to `to_google_request(request)`, clone it first: `let model = request.model.clone();`.
  *Why:* `request` is moved by value into the first function; subsequent use is a borrow-of-moved-value error.

## Audit-and-fix workflow before release candidate

**Trigger:** User asks to "audit the project", "do a full audit", "prepare a release candidate", or similar.

1. **Read the full codebase.** Open every `.rs` source file across all crates. Compare against the project's specification docs (e.g. `NEXXUS_SPECIFICATION_V2.md`) and ADRs under `docs/adr/`. List every mismatch as a finding (severity: CRITICAL/HIGH/MEDIUM/LOW).

2. **Verify golden vector fixtures.** `cargo test --workspace` must pass all fixtures under `crates/nexxus-core/tests/fixtures/` (01–05 plus `wire_ping_v2.hex`). Any fixture mismatch is a finding.

3. **Fix findings.** Apply patches per finding. Each fix must keep `cargo test --workspace` green and `cargo clippy -D warnings` clean.

4. **Produce documentation deliverables.** After fixes land, write two files at the repo root:
   - `AUDIT_REPORT_<YYYY-MM-DD>.md` — findings table (module, problem, status, fix), verification results, remaining risks.
   - `USER_GUIDE_<YYYY-MM-DD>.md` — CLI interface, wire protocol format, opcodes table, payload structures, API signatures, architecture overview, limitations.

5. **Commit and push.** `git add -A && git commit -m "...", then `git pull --rebase origin main && git push origin main`.

**Recommended severity scale:** CRITICAL = breaks consensus/interop; HIGH = security or protocol violation; MEDIUM = hygiene or spec drift; LOW = cosmetic.

### Additional pitfalls discovered during audits

#### redb table iteration

- **`AccessGuard<V>` from `table.iter()` cannot be dereferenced with `*key`, `key.as_ref()`, or `key.into_inner()`.** Use `key.value()` which returns `V::SelfType<'_>` (for fixed-width keys like `[u8; 32]`, this is `&[u8; 32]`).
  *Why:* redb's `AccessGuard` wraps a page guard; it exposes `value()` not `Deref`. Casting via `as_ref()` or `into_inner()` does not exist on this type.

- **redb 2.x has no `create_table` on write transactions — `wtx.open_table(def)` creates the table when it is missing.** Create every schema table eagerly in `open()` inside one write tx, so legacy databases written without a table stay readable.
  *Why:* reads against a missing table fail with `TableError::TableDoesNotExist`; eager creation at open upgrades old stores in place instead of crashing every read.

- **Scope the table guard in a block before `wtx.commit()`.** `let mut t = wtx.open_table(..); ... wtx.commit()` is a borrow error because the table mutably borrows the tx — wrap the table use in `{ ... }` so it drops first.
  *Why:* redb's `Table` holds the borrow until dropped; `commit()` needs the transaction back.

- **Treat `Err(redb::TableError::TableDoesNotExist(_))` on reads as an empty result** (`None` / `Vec::new()`), not an error.
  *Why:* a missing table in an older store means "no data yet", not corruption — propagating it turns every read on a legacy DB into a hard failure.

#### Clippy 1.99 quirks

- **`0 | HARDENED` triggers `clippy::identity_op`.** Write `HARDENED` directly instead of `0 | HARDENED` in const arrays.
  *Why:* Clippy flags `x | 0` (or `0 | x`) as a no-op bitwise OR.

#### Git push auth

- **If `git push origin main` over HTTPS fails with "could not read Username", switch to SSH remote.** `gh auth status` may show "not logged in" while SSH keys still authenticate (`ssh -T git@github.com`).
  *Why:* `credential.helper` may point to `gh auth git-credential` which requires an authenticated `gh` session; SSH uses `ssh-agent` keys independently.
  *Fix:* `git remote set-url origin git@github.com:<owner>/<repo>.git` then `git push origin main`.

## Verification sequence (always run all three)

```bash
export PATH="$HOME/build/bin:$PATH"
cargo build --workspace
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
```

Exit only when all three report clean.

## Phase-gated verification for multi-phase plans

When work proceeds as a written plan with phases, gate EVERY phase — do not batch verification to the end of the plan: `cargo test --workspace`, `cargo clippy --workspace --all-targets` in BOTH the default and `--no-default-features` configurations, `cargo build --release --workspace`, and a live smoke of the daemon binary with real env vars. Mark the phase done in the plan file only after all gates pass.
*Why:* feature-gated code compiles differently per configuration, so a single-config clippy run hides warnings in the config you skipped; a phase marked done without its gates is an unverified claim, not a milestone.

## Offline cargo registry

- **Before patching against a dependency's API in an offline environment, read the vendored source in the cargo registry cache** — e.g. `R=$(ls -d $CARGO_HOME/registry/src/*/arti-client-0.47.0); grep -rn "pub fn launch_onion_service" $R/src/`. Guessing signatures from memory costs a full crate rebuild per wrong guess.
  *Why:* the compiler only reports a signature mismatch after recompiling the dependency graph; the local source answers the same question in milliseconds.

## Embedding a Rust crate into an Android Gradle build (JNI + NDK)

- **See `references/android-jni-ndk.md`** for the full recipe: module layout (crate root next to AGP files), `build-rust.sh` with per-ABI NDK clang linkers via `CARGO_TARGET_<TRIPLE>_LINKER`, jniLibs + incremental preBuild Exec task, hex-string JNI contract (binary data crosses JNI as hex), `RustBridge`-with-Kotlin-fallback pattern, host `cargo test` vectors to run BEFORE cross-compiling, plus offline-Gradle pitfalls for a new module (lint-gradle cache, never disable extractDebugAnnotations, daemon OOM → `--no-daemon -Dorg.gradle.jvmargs=-Xmx4g`) and the crypto-migration compatibility rule (byte-identical container layout, KDF changes must be documented).
  *Why:* this is the repeatable path for moving fork logic (parsers, crypto) into Rust inside the Android build without a codegen toolchain (JNI over UniFFI for phase 1).

## Disk free space without unsafe

- **Use `fs2::available_space(path)` for free-disk reporting** when the workspace denies `unsafe` — hand-rolled `statvfs` FFI is out, `fs2` is the safe wrapper.
  *Why:* workspace lint policy forbids `unsafe` blocks, so the safe wrapper is the only compliant route to statvfs.

---

*Class-level skill. Covers: cargo workspace setup, feature-gating optional deps, clippy -D warnings compliance, redb storage, X25519 DH via curve25519-dalek, code audit and findings remediation workflow.*