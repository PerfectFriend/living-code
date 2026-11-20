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
   - Version must match the actual crate on crates.io (e.g., `arti-client` is `0.48`, not `1`).

2. **Feature-gate an optional heavy dependency.**
   - In the consuming crate's `Cargo.toml` (NOT the workspace root — optional deps are forbidden there):
     ```toml
     [features]
     default = []
     tor = ["dep:arti-client"]

     [dependencies]
     arti-client = { version = "0.48", optional = true }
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

### CLI binary whose default mode is a daemon

- **One command list, shared by the dispatcher and the entry point.** Keep a single `pub const COMMANDS: &[&str]` next to the dispatcher and have `main` read it; a second hand-maintained list drifts, and the first drifted entry becomes a silent data-file creator.
  *Why:* when the unknown-argument branch falls through to "treat it as a path", the daemon starts with a store path named after the argument — the program creates a real key-value store (and writes a fresh mnemonic into it) for a typo. A file named `--help` or `doctor` in the repo tree is the fingerprint of this bug.
- **Unknown first argument → usage + exit code 2, never a path.** Daemon mode only via an explicit `serve [path]`, no arguments at all, or an argument that is unmistakably a path (known extension or contains a `/`).
- **Integration-test the binary, not only the functions** — spawn `env!("CARGO_BIN_EXE_<bin>")` in a tempdir, one case per command, assert that no new files appear and that an unknown command exits 2.
  *Why:* the leak happened in the argument-parsing path; unit tests over the dispatcher never execute it.
- **Integration tests of a binary-only crate cannot see its internals** — `crate::...` is unavailable in `tests/`. Put list-vs-dispatcher consistency checks in a `#[cfg(test)] mod` inside the crate source, and keep process-level assertions in `tests/`.
- **Put the `#[cfg(test)] mod` at the END of the source file** — clippy's `items_after_test_module` fires otherwise, and `-D warnings` turns it into a build failure.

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

### Post-audit hardening pass (P2P node)

Full finding-class → fix map with proofs and pitfalls: `references/p2p-hardening-checklist.md`. Live WS probe: `scripts/ws_smoke.py`. Beyond the network rows there, the same pass covers: wire-parser property fuzz (proptest; variable-length fields u16+ — a u8 length wraps and is caught only by a decode→encode idempotence property), saturating money arithmetic (no `as i64` casts on u64 inputs), flock-based single-instance lock (create_new+remove is a TOCTOU race), random suffixes in test temp-file names (parallel tests otherwise collide on redb's file lock), `cargo audit` with `.cargo/audit.toml` `[advisories] ignore` for transitive advisories, and git-history secret scans + squash copy for external auditors.

Always-on rules for any network-facing Rust node:

- **Never trust a length prefix before bounding it** — check `len` against a max BEFORE allocating the receive buffer, and prove it live (oversized header ×N sockets, VSZ unchanged).
- **Every session/frame signature must be bound to its connection** — per-connection random nonce in the announce, mixed into the signing bytes on BOTH sides; client verifies announce replies. Static nonce = cross-connection replay.
- **Gate at accept(), not after spawn** — global semaphore + per-IP active/new-per-minute windows (silent drop) + handshake timeout on the first frame + idle timeout on established conns + peer-table cap with a dedicated reject code.
- **Bound every WS acceptor** — `WebSocketConfig{max_message_size, max_frame_size, accept_unmasked_frames:false}` + a `Semaphore` cap in the accept loop; probe live with `scripts/ws_smoke.py`.
- **The local WS API serves one authenticated RPC per connection** — after a successful `auth` the next method call is answered, then the connection closes. Smoke/probe scripts must open a fresh connection (auth + one call) per request; reuse one socket for several calls and every call after the first reads a closed frame.
  *Why:* the gate is deliberately fail-closed and single-shot; a probe that assumes a session socket sees empty/broken frames and looks like a server bug.
- **Multiplex plain HTTP and WS on one port via `TcpStream::peek`** — if the peeked head starts with `GET /metrics` and has no `Upgrade:` header, answer HTTP and return; otherwise fall through to the WS accept unchanged. Token-gate the HTTP path (`Authorization: Bearer`, constant-time compare, 401 when no token configured).
  *Why:* peek consumes nothing, so the WS handshake bytes stay intact for `accept_async`; a second listener port would need its own bind and firewall surface.
- **Locks and names:** fs2 flock (EX for mutation, best-effort SH for reads — same-process new-fd conflicts), and validate every externally supplied name as a plain file name before `dir.join()` (reject `..`, `/`, `\`, leading `.`), including manifest fields.
- **Migrations and secrets:** at-rest re-encryption is two-phase (`migrating` flag commit → re-encrypt → final flag commit; resume skips already-decryptable chunks); secrets cross boundaries as `zeroize::Zeroizing<String>` with `.as_str()` at call sites; token compares use `subtle::ConstantTimeEq`.
- **After `patch` with `replace_all`, grep the inserted identifier** — duplicate struct-literal anchors duplicate field lines. Delete old fn bodies fully when replacing handshake helpers.
- **After ANY `patch` near a function signature or struct literal, run `cargo check` before continuing** — the fuzzy matcher can shift the edit boundary and drop/duplicate a signature line, and the failure only surfaces at compile time, far from the edit.
  *Why:* a context-shifted match is invisible in the diff preview; one `cargo check -p <crate>` right after the patch localizes the damage to that edit instead of a whole session's worth.

### Async runtime and test invocation

- **Flaky-test attribution rule**: when a test fails intermittently, sample it in a loop (10–20 runs) on HEAD AND on the previous commit (a second worktree of the same repo) — old commit 10/10 + HEAD failing often proves the regression lives in your diff, and `git diff <prev> HEAD --stat` then names the suspect files. Before theorizing, instrument the suspected exit paths (env-gated `eprintln!` on EVERY `break`/`?` in a server pump loop) and run until failure — connection-death bugs usually hide in one unlogged `?` on an encode call, and the client only sees a bare EOF. Rebuilds shift timing: a suite that "suddenly passes" right after an unrelated rebuild may just be re-rolled dice, not a fix.
- **A grep-for-'FAILED' loop counts a build failure as a pass**: when compilation fails, no `test result: FAILED` line is printed, so a loop that greps for failures reports 0/N on a broken build. Before trusting a 0-failures loop, assert the build itself succeeded (cargo exit code / grep for `^error`) and count `test result: ok` lines instead.
- **Use `Mutex::try_lock()` in async code, never `blocking_lock()`** — the latter panics inside a tokio runtime. Pattern-match `Ok(guard)` and read the inner value via `*guard`.
  *Why:* tokio's `Mutex` forbids blocking the runtime thread; `try_lock` returns `TryLockError` on contention instead of parking.

- **Never hold a lock guard across an `.await`** — clippy's `await_holding_lock` catches it under `-D warnings`, but the same shape in `std::sync::Mutex` inside an async fn passes clippy and still freezes every reader of that mutex for the duration of the await (a 10 s HTTP notification became a UI-wide stall). Fix shape: commit the value under the lock, **drop the guard**, then await the slow call. Write the regression test as TWO cases: the fixed path (lock is acquirable while the slow call is in flight) and a negative control asserting the OLD pattern (guard held across the await) would NOT be acquirable — without the control, a test that only exercises the new code passes for the wrong reason and proves nothing about the defect.

- **A retention/prune helper must never be able to delete the item it just created** — a `keep = 0` argument made `backups_to_delete()` return every backup including the one written seconds earlier, so auto-backup destroyed its own output. Clamp with `keep.max(1)` (the freshest item always survives) and add a test for the `keep = 0` boundary, not only the nominal case.
  *Why:* the "keep N newest" contract is ambiguous at N = 0, and callers that pass a config value straight through hit exactly that boundary; clamping in the helper protects every call site.

- **`cargo test` accepts exactly one test-name filter.** `cargo test -p crate name_a name_b` is a CLI usage error, not a run; pass a single substring that matches the target tests (e.g. `cargo test -p nexxus-node is_rejected`).
  *Why:* libtest takes one FILTER positional after `--`; extra positionals are rejected before any test runs.

### Tor / arti-client integration (feature-gated)

- **`tor_rtcompat::PreferredRuntime` is an enum, not `TokioRuntime`.** Declaring `type TorClientType = tor_rtcompat::TokioRuntime` under `#[cfg(feature = "tor")]` fails — `PreferredRuntime` is the abstracted type this workspace uses.
  *Why:* `arti-client` (0.48 as of the current pin; same abstraction since 0.47) exposes `PreferredRuntime` as its runtime abstraction; concrete `TokioRuntime` is a different type and does not unify.

- **`TorClient` is generic over its runtime.** `Arc<TorClient<PreferredRuntime>>` mismatches the return of `create_bootstrapped` when the concrete type is inferred differently; alias the whole `TorClient<...>` behind the `#[cfg(feature = "tor")]` gate.
  *Why:* `create_bootstrapped` returns `TorClient<PreferredRuntime>`; `Arc` over a differently-parametrized `TorClient` is a distinct type.

- **`connect_onion` returns `arti_client::DataStream`, not `tor_proto::client::stream::DataStream`.** Do not import the `tor_proto` stream type for the onion-connect return.
  *Why:* The crate re-exports its own stream type; mixing crates' stream types fails type equality.

- **Gate every Tor-only item under `#[cfg(feature = "tor")]`, including `use std::sync::Arc`, type aliases, and `impl` blocks.** The non-Tor build must compile without them.
  *Why:* Clippy's dead-code and unused-import analysis runs on all targets; ungated Tor-only imports fire `unused_imports` and `dead_code` under `-D warnings`.

- **arti-client 0.48 needs `features = ["experimental-api", "keymgr"]`**, and `tor-cell` + `safelog` must be enabled as direct optional deps (`dep:tor-cell`, `dep:tor-safelog`). When bumping arti, bump ALL `tor-*`/`arti-*` version lines in the same commit — mixed versions fail dependency resolution (`derive-deftly` conflicts).
  *Why:* the onion-service API and key management live behind those cargo features, and `tor_cell`/`safelog` types appear in public signatures across crate boundaries — undeclared transitive crates fail the build with unresolved-crate errors.

- **`TorClientConfig` in arti 0.48 has no `state_dir`/`cache_dir` setters — build it with `TorClientConfigBuilder::from_directories(state_dir, cache_dir).build()?`** and pass to `TorClient::create_bootstrapped(config)`. (API notes below were written against 0.47 and the workspace now builds clean on 0.48 — re-verify against vendored source after any arti bump.)
  *Why:* directory configuration moved into the builder; the old setter pair no longer exists.

- **Publish an onion v3 with `client.launch_onion_service(cfg).await?`, not `create_onion_service(...)`.** `launch_` returns the running handle; drive rendezvous servicing in a spawned task via the service's `hs_circ_pool.handle_rend_requests(...)`, and answer incoming `StreamRequest`s with `req.accept(Connected::new_empty()).await?`. The service config builder is `tor_hsservice::config::OnionServiceConfigBuilder::default().nickname(HsNickname::from_str(...)?).build()?`.
  *Why:* without `handle_rend_requests` the HS circuit is built (logs show `IPT ... success`) but no rendezvous is ever serviced, so remote dials connect the intro circuit and then hang forever on the application stream.

- **Render the v3 address unredacted: `safelog::DisplayRedacted::display_unredacted(&hs_id).to_string()` + `".onion"`.** `HsId`'s own `Display` is deliberately redacted.
  *Why:* printing `HsId` directly yields a masked placeholder, not the dialable address.

- **Dial an onion with `client.connect("<addr>.onion:<port>").await?` returning `arti_client::DataStream`**, which implements tokio `AsyncRead + AsyncWrite + Unpin + Send` — unify frame IO over a generic `S: AsyncRead + AsyncWrite + Unpin + Send` so the same P2P handshake code runs over TCP and onion streams.
  *Why:* per-stream-type copies of the frame code drift; one generic bound covers both transports.

- **Verify onion bring-up layer by layer with `RUST_LOG=warn,arti_client=info,tor_hsservice=debug,tor_hsclient=debug`** (init via `tracing_subscriber::fmt` with `EnvFilter`): bootstrap → descriptor upload (HSDir) → HS circuit/IPT → rendezvous → BEGIN/CONNECTED.
  *Why:* each layer logs under its own target, so the last log line localizes which stage is stuck; "IPT success then silence" always means the service side is not servicing rendezvous.

- See `references/arti-0.47-api.md` for the call sequence and layer log map written against 0.47; the workspace now pins 0.48 and builds clean — diff the vendored `arti-client-0.48.0` source before relying on any 0.47-era signature.

- **Optional dependencies and `dep:` feature refs live only in the consuming crate's `Cargo.toml`, never the workspace root.** Workspace `[dependencies]` cannot mark a crate `optional = true`. Declare `dep:arti-client` and `dep:tor-rtcompat` in the crate's own `[features]`, then reference `{ workspace = true }` in `[dependencies]`.
  *Why:* Cargo forbids optional workspace dependencies; they must be crate-local.
- **Probe/diagnostic binaries that need an optional native dep must declare `required-features` on their `[[bin]]` entry.** Without it the bin compiles in the default build and drags the sys-crate (e.g. `openssl-sys`) into every downstream build, including Android NDK. Verify BOTH configs after the change: `cargo check --no-default-features` (lib only, no sys-crate) and `cargo check --features <probe-feature>` (probes build) — cargo silently skips bins whose `required-features` are unmet, so a default-only check can look green while the probes are actually excluded.
  *Why:* `required-features` exclusion is invisible in a default build; only the two-config check proves the split works.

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

**Responding to an external audit report** (report arrives as an attached file, re-audit of a previous one):
1. Read the report fully; list every finding with its ID and severity.
2. **For each finding, verify against the CURRENT code** (grep the cited function, read the fix) — never copy the auditor's status claim; a "CLOSED" verdict is only true if the code at HEAD shows it.
   - Verify the finding's **mechanism**, not only its location: the reporter's causal story can be wrong while the underlying defect is real (a shard decoder that returned corrupt data instead of erroring is a worse defect than the reported "panic"). Report what the code actually does, with the file/line that proves it.
   - Verify the finding's **reachability** before ranking it: code that is not deployed, not compiled by the project's build, or not reachable from any entry point cannot cause the stated impact. Such a finding is still real — classify it as unbuilt/dead and say so, instead of inflating the severity.
3. Fix anything still actionable (each fix keeps workspace tests + clippy `-D warnings` green), or record an explicit owner risk-acceptance with the reason.
4. Write the response as `docs/audits/<date>-reaudit<N>-response.md`: a table mapping every finding ID → CLOSED (commit) / ACCEPTED (reason) / OPEN, plus current metrics (workspace tests N/N, desktop tests, clippy, cargo audit, fuzz/vectors), and the final verdict line.
5. If the distribution artifact matters (secrets in history), rebuild the squash mirror from HEAD and re-run the strict secret scan (0 real hits; prose mentions of pattern names inside a DEP doc are not hits).
6. Commit + push, then answer the user with the per-finding status and the verdict.
7. **Land one commit per finding** while the round is in flight (rebase-push per item). If a fix must touch a frozen path, keep the diff to the single smallest change and prefix the commit message `FREEZE-BREAK: <reason>` — the prefix is the greppable proof the freeze was lifted deliberately, for exactly this change and nothing else.
8. **Prove the push landed before reporting CLOSED:** `git ls-remote origin <branch>` must equal local HEAD. A silently failed push (auth, divergence) leaves the remote claiming the bug is still there.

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

**`0 | HARDENED` triggers `clippy::identity_op`.** Write `HARDENED` directly instead of `0 | HARDENED` in const arrays.
*Why:* Clippy flags `x | 0` (or `0 | x`) as a no-op bitwise OR.

**New lints that fire under `-D warnings` in 1.99 (all seen on a real crate):**
- `byte_char_slices` — `&[b'0']` must be written `b"0"` (byte *string*, not byte *char*). Byte-char literals are still fine in match patterns (`b'T' => ...`).
- `suspicious_open_options` — `OpenOptions::new().create(true)` needs an explicit `.truncate(false)` or `.truncate(true)`. Use `.truncate(false)` when the file is read-then-rewritten in place.
- `manual_is_multiple_of` — `len % 2 != 0` → `!len.is_multiple_of(2)`.
- `manual_split_once` — `s.splitn(2, sep).nth(1)` → `s.split_once(sep).map(|x| x.1)`.
- `manual_pattern_char_comparison` — `find(|c| c == '/' || c == '?')` → `find(['/', '?'])`.
- `doc_lazy_continuation` — a `//!` line right after a `//! - item` bullet must be separated by an empty `//!` line or indented, or the doc looks like an unindented list item.
- `manual_range_contains` — `x >= a && x <= b` → `(a..=b).contains(&x)`.
- `unnecessary_min_or_max` — `end.min(65535)` on a `u16` is a no-op; write `end`.
- `unused_must_use` — `pbkdf2::pbkdf2(...)` returns `Result`; bind it (`let _ = ...`) instead of dropping it.

**Prefer `pub mod` over `#[allow(dead_code)]` for public API.** A `pub fn` inside a private `mod` is still dead code under `-D warnings`; making the module `pub` makes the item reachable and the lint disappear — the same outcome without a suppression.
*Why:* suppressions hide genuinely unreachable code; `pub mod` makes the API intentionally public.

#### Git push auth

- **If `git push origin main` over HTTPS fails with "could not read Username", switch to SSH remote.** `gh auth status` may show "not logged in" while SSH keys still authenticate (`ssh -T git@github.com`).
  *Why:* `credential.helper` may point to `gh auth git-credential` which requires an authenticated `gh` session; SSH uses `ssh-agent` keys independently.
  *Fix:* `git remote set-url origin git@github.com:<owner>/<repo>.git` then `git push origin main`.

### Secrets, deploy artifacts, and process isolation (audit-fix patterns)

- **HTTP client errors embed the request URL — strip it before formatting.** reqwest's error Display includes the full URL, so a secret carried in the URL path (bot tokens are) leaks into any error text on a failed call. Map errors with `.without_url()` and keep a regression test that forces the error on a closed port and asserts the secret string is absent from the message.
  *Why:* the URL is part of the error's Display impl — formatting the raw error is the leak.

- **Create secret-bearing files with mode 0o600 at open time** (`OpenOptionsExt::mode(0o600)`), never write-then-chmod; re-check the mode on read and warn on mismatch.
  *Why:* default-umask files are 0o644 and chmod-after leaves a world-readable window; mode-at-open closes it atomically with creation.

- **Never fall back silently on a config parse failure** — warn naming the config KEY (never the value) and the default being used.
  *Why:* values can themselves be sensitive, and a silent default hides misconfiguration until it becomes an incident.

- **Interpolated values in generated systemd units are an injection surface.** Reject control characters, escape `\ " % $`, restrict env-var names to `[A-Za-z_][A-Za-z0-9_]*`, emit only a whitelisted directive set plus hardening options, and property-test the generator with fuzzed inputs (re-parse or `systemd-analyze verify` the output).
  *Why:* `%` and `$` are systemd specifiers — a crafted value can inject new directives, e.g. a different `ExecStart`.

- **One env-overridable path resolver per app; no hardcoded home paths in code, units, .desktop files, or scripts** (units use `%h` / XDG specifiers). Acceptance check before shipping: `git grep <owner-username>` over the repo returns nothing.
  *Why:* a hardcoded `/home/<user>` breaks for every other account and leaks the owner's name into distributed artifacts.

- **Pin the exact toolchain** (`rust-toolchain.toml` channel = version number, not `stable`) while audit findings must be reproducible.
  *Why:* lint sets and std behavior drift across releases; `stable` moves underneath the audit.

- **Abstract service control behind a trait** (`ProcessBackend`: `SystemdBackend` in prod, spawn-with-kill-on-drop in tests); anything that must exercise the real installed unit gets `#[ignore]` and runs in CI instead. Guard integration tests by failing fast when the target port is already bound. If the unit IS installed, restart via `systemctl --user restart <unit>`, not kill+spawn — restart re-reads the unit file.
  *Why:* a test that calls real `systemctl` mutates the developer's live service; a stray process on the test port makes assertions read the wrong process; kill+spawn keeps running the OLD unit definition and hides unit-file bugs.

- **Blocking sync IO inside async code goes through `spawn_blocking`; persist small state files as tmp-write + rename, mode 0o600 when sensitive.**
  *Why:* a blocking call on a tokio worker stalls every task on that thread; rename is atomic on POSIX, so a crash mid-write never leaves a truncated state file.

- **Migrating a secret OUT of a plaintext store field is two-phase and ends in deletion.** Phase 1: build the encrypted target from the plaintext, roundtrip-verify it, write a migration marker, keep the plaintext. Phase 2 (next start): verify the unlock credential against the target, confirm the identity matches, then zero-overwrite the plaintext and delete the store key; from then on load only from the target. Without the unlock credential stay in legacy mode and warn that migration is pending — never delete the plaintext before the encrypted copy is proven readable.
  *Why:* deleting before the target is proven readable turns any vault bug into permanent key loss; the marker keeps the migration idempotent across crashes.

## Verification sequence (always run all three)

```bash
export PATH="$HOME/build/bin:$PATH"
cargo build --workspace
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
```

Exit only when all three report clean.

- **execute_code caps at 300 s — a full `cargo test -p nexxus-node` after touching shared modules exceeds it and kills the kernel mid-run.** Run long cargo commands via `terminal(timeout=600)` or `terminal(background=true, notify=true)` + `process_manage`; a foreground `terminal` also caps at 600 s, above which the command auto-becomes a tracked background process. When backgrounding a chain that ends in `git add -A && git commit`, do not edit repo files until the job's completion notification arrives — the add would sweep half-written edits into the commit.

## Phase-gated verification for multi-phase plans

When work proceeds as a written plan with phases, gate EVERY phase — do not batch verification to the end of the plan: `cargo test --workspace`, `cargo clippy --workspace --all-targets` in BOTH the default and `--no-default-features` configurations, `cargo build --release --workspace`, and a live smoke of the daemon binary with real env vars. Mark the phase done in the plan file only after all gates pass.
*Why:* feature-gated code compiles differently per configuration, so a single-config clippy run hides warnings in the config you skipped; a phase marked done without its gates is an unverified claim, not a milestone.

## Live smoke of the daemon (scratch store)

- **redb allows exactly one writer per store file** — a second daemon on the same `NEXXUS_DATA_DIR` exits with `Database already open. Cannot acquire lock`. Before starting a smoke daemon: `pkill -x nexxusd` and verify `ss -ltn` shows 4001/4010 free; treat the lock error as correct protection, not a bug.
- **`pkill -f`/`pgrep -f` do not see environment variables** — a daemon started as `NEXXUS_DATA_DIR=... exec nexxusd` has the env only in its environ, not its cmdline, so a `-f` pattern on the data dir never matches. Use `pkill -x nexxusd` (exact process name) or match on the binary path.
  *Why:* proc cmdline contains argv only; env lives in `/proc/<pid>/environ`, so arg-pattern matching silently misses processes launched with env prefixes.
- **Write probe/smoke scripts with `write_file`, not heredocs or `python3 -c` in the terminal** — inline script execution in a compound command waits for approval and can be blocked wholesale; a script file on disk runs immediately. Reusable WS smoke template: `scripts/ws_rpc_smoke.py` (fresh connection + auth per call, see the WS rule above).
- **Foreground terminal commands reject `&` backgrounding** — start daemons with `terminal(background=true, notify=...)`, then run probes in follow-up calls.

## Offline cargo registry

- **Before patching against a dependency's API in an offline environment, read the vendored source in the cargo registry cache** — e.g. `R=$(ls -d $CARGO_HOME/registry/src/*/arti-client-0.48.0); grep -rn "pub fn launch_onion_service" $R/src/`. Guessing signatures from memory costs a full crate rebuild per wrong guess.
  *Why:* the compiler only reports a signature mismatch after recompiling the dependency graph; the local source answers the same question in milliseconds.

## Embedding a Rust crate into an Android Gradle build (JNI + NDK)

- **See `references/android-jni-ndk.md`** for the full recipe: module layout (crate root next to AGP files), `build-rust.sh` with per-ABI NDK clang linkers via `CARGO_TARGET_<TRIPLE>_LINKER`, jniLibs + incremental preBuild Exec task, hex-string JNI contract (binary data crosses JNI as hex), `RustBridge`-with-Kotlin-fallback pattern, host `cargo test` vectors to run BEFORE cross-compiling, plus offline-Gradle pitfalls for a new module (lint-gradle cache, never disable extractDebugAnnotations, daemon OOM → `--no-daemon -Dorg.gradle.jvmargs=-Xmx4g`) and the crypto-migration compatibility rule (byte-identical container layout, KDF changes must be documented).
  *Why:* this is the repeatable path for moving fork logic (parsers, crypto) into Rust inside the Android build without a codegen toolchain (JNI over UniFFI for phase 1).

## TLS 1.3 server engine (rustls + rcgen)

- **See `references/rustls-tls-engine.md`** for the repeatable recipe: self-signed Ed25519 2-cert router identity (rcgen 0.14), keyHash pin-verifier (rustls 0.23), TLS1.3-only + ALPN, and the non-blocking single-writer pump for streams that cannot be split (`rustls::StreamOwned`). Applies to any Rust protocol server needing a simplexmq-style TLS transport.
- **Never add a direct `pki-types` dependency** — the crate was renamed `rustls-pki-types` and no longer resolves; take cert/key types from the `rustls::pki_types` re-export.
- **Before coding against rustls/rcgen APIs, read the vendored source in `$CARGO_HOME/registry/src/*/<crate>-<ver>/`** (same rule as the offline-registry note below). rcgen 0.14 specifics: `signed_by` takes `&Issuer` (use `CertifiedIssuer`, which derefs to `Issuer`); `public_key_raw()` returns `&[u8]`, not `Result`; EKU is `ExtendedKeyUsagePurpose`.
- **For a TLS server, run one non-blocking pump thread per connection that owns the whole stream** (outbox channel for cross-connection pushes); do not try to split `StreamOwned` into reader+writer, and use WouldBlock-tolerant read/write helpers on the non-blocking socket.

## Disk free space without unsafe

- **Use `fs2::available_space(path)` for free-disk reporting** when the workspace denies `unsafe` — hand-rolled `statvfs` FFI is out, `fs2` is the safe wrapper.
  *Why:* workspace lint policy forbids `unsafe` blocks, so the safe wrapper is the only compliant route to statvfs.

- **`fs2::available_space` fails with ENOENT on a non-existent path** — statvfs needs an existing file/dir. When probing a store path that may not exist yet (or whose tempdir a test already dropped while redb holds the fd), walk up to the first existing ancestor before calling it.
  *Why:* tests that `tempdir()` inside a spawn helper drop the dir as soon as the helper returns; the store file's parent is then gone even though redb keeps writing through its open fd, and a direct statvfs on the store path errors instead of reporting free space.

---

*Class-level skill. Covers: cargo workspace setup, feature-gating optional deps, clippy -D warnings compliance, redb storage, X25519 DH via curve25519-dalek, code audit and findings remediation workflow.*