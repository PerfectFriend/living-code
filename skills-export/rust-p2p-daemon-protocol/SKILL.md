---
name: rust-p2p-daemon-protocol
description: Use when building a Rust P2P network daemon protocol layer.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [rust, p2p, daemon, protocol, kademlia, redb, smp]
    related_skills: []
---

Class-level skill for building Rust P2P network daemon protocols: wire frame codec, Kademlia routing table, opcode dispatcher, persistent chunk store, and encrypted envelope relay. Applies to NeXXus-Node and similar projects.

## When to use

Building a Rust binary (`nexxusd`) that speaks a framed binary P2P protocol over TCP, maintains a Kademlia-style routing table, persists chunks to redb, and relays encrypted SMP envelopes. Covers all phases: skeleton → wire codec → routing → opcode dispatcher → full protocol integration → testing.

## Procedure

### 1. Scaffold the crate skeleton
```toml
# crates/nexxus-node/Cargo.toml
[dependencies]
nexxus-core = { workspace = true }
nexxus-econ = { workspace = true }
thiserror = { workspace = true }
redb = { workspace = true }
tokio = { version = "1", features = ["full"] }
rand = { workspace = true }
hex = { workspace = true }
sha2 = { workspace = true }
ed25519-dalek = { workspace = true }
curve25519-dalek = { workspace = true }
arti-client = { version = "0.47", optional = true, features = ["onion-service-service", "onion-service-client"] }
tor-rtcompat = { version = "0.47", optional = true, features = ["native-tls"] }
```

### 2. Wire frame codec (net/frame.rs)
- Length-delimited: 4-byte BE length || frame (header || payload).
- Header v3 = 110 bytes: magic `NEXX`(4) + version `0x03`(1) + opcode(1) + req_id u32_be(4) + payload_len u32_be(4) + checksum sha256(32) + Ed25519 sig(64).
- `send_frame<T: Payload>(stream, opcode, request_id, &payload)` — zero signature in Phase 7; signing handled at application layer.
- `recv_frame(stream)` → `(Opcode, u32, Vec<u8>)`.
- `MAX_FRAME_LEN = 1 << 22` (4 MiB) to bound memory.

### 3. Routing table (net/routing.rs)
- Kademlia k-buckets over `NodeId` XOR distance.
- `bucket_index(a, b)`: MSB of `a XOR b`, clamped to 255 (not 256 — bucket count is 256, indexes 0..255).
- `insert(peer)`: on existing `node_id`, `remove` then `push_front` with the **new** peer object (not the old one — the old record's address would be stale).
- `find_node(target, count)`: closest peers by XOR distance.

### 4. Chunk store (storage.rs)
- redb `TableDefinition<[u8; 32], &[u8]>` named `"chunks"`, key = `ChunkHash [u8;32]`, value = raw bytes.
- `put_chunk(hash, data)` / `get_chunk(hash)` with read/write transactions.
- `#[allow(dead_code)]` on struct fields used only in `main.rs` (not in tests) to satisfy clippy `-D warnings`.

### 5. Opcodes dispatcher (net/network.rs)
- `P2pNetwork` holds `our_id: NodeId`, `identity: Identity`, `x25519_secret: [u8;32]`, `x25519_pub: MontgomeryPoint`, `listen_addr`, `bound_addr`, `routing`, `store`.
- `run(self: Arc<Self>)` — bind listener, capture `local_addr()` into `bound_addr`, accept loop, spawn one task per connection.
- `bound_addr()` — poll until `Some`, then connect to the real port (port `0` means OS-assigned; `listen_addr` alone is not enough).
- Client methods: `dial_find_node`, `dial_announce`, `send_node_announce`, `fetch_chunk_from_peer`, `send_smp_envelope`, `send_epoch_finalize`.
- Opcode handlers:
  - `Ping`/`Pong` — echo with same request_id.
  - `NodeAnnounce` — decode `NodeAnnounce` (node_id[32] || ip u32 || port u16), insert peer into routing table, respond with own `NodeAnnounce`.
  - `StoreChunk`/`StoreChunkAck` — persist to redb via `store.put_chunk`, send `StoreChunkAck { hash }`.
  - `FetchChunk`/`FetchChunkResp` — look up in redb, send `FetchChunkResp` with data or `ErrorResponse` code `0x0002` (chunk not found).
  - `PorChallenge`/`PorResponse` — response = SHA-256(chunk_data || seed); if chunk missing, `ErrorResponse` code `0x0003`.
  - `KadFindNode`/`KadNodesFound` — return closest peers from routing table.
  - `SmpEnvelope` — decrypt with static X25519 secret via `SmpEnvelope::open`; on success send `Pong`, on failure `ErrorResponse` code `0x0004`.
  - `EpochFinalize` — verify each Ed25519 committee signature over `epoch_number || merkle_root || total_bytes`; if all valid send `Pong`, otherwise `ErrorResponse` code `0x0005`.
  - `ErrorResponse` — log nothing, no action.

### 6. Payloads (nexxus-core/src/wire/payloads.rs)
- Add `NodeAnnounce` struct with `Payload` impl: `node_id[32] || ip u32 || port u16`.
- Make `X25519_BASEPOINT` `pub const` so `nexxus-node` can reach it as `nexxus_core::wire::payloads::X25519_BASEPOINT`.
- `SmpEnvelope::seal` / `SmpEnvelope::open` already exist (Phase 5).

### 7. Main entry (src/main.rs)
- Parse CLI arg for store path; `NEXXUS_LISTEN` env or default `127.0.0.1:4001`.
- Generate `NodeId` via `OsRng`, open `ChunkStore`, construct `P2pNetwork`, run under Tokio runtime.
- `hex_encode(our_id.0)` — not `&our_id.0` (clippy `needless_borrows_for_generic_args`).
- `mod net; mod storage; mod tor;` before the `use` statements that reference them.

### 8. Tor feature (src/tor.rs)

- `arti-client 0.47` + `tor-rtcompat 0.47` (feature `native-tls`), both optional behind `--features tor`.
- `TorSession` wraps `TorClient<PreferredRuntime>` from `tor_rtcompat::PreferredRuntime`.
- `TorClient::create_bootstrapped(TorClientConfig::default())` — real bootstrap; connect to onion v3 via `client.connect(onion_addr)` returning `DataStream`.
- Without `--features tor`, `TorSession::new()` returns `Err("Tor feature disabled — rebuild with --features tor")`.
- `connect_onion(&str)` takes a `"...onion:4001"` address; `our_onion()` returns `Option<&str>` for the hidden service address.
- Do **not** use `TokioNativeTlsRuntime` or `TokioRuntime` directly — they don't exist as exported types in `tor-rtcompat 0.47`; use `PreferredRuntime`.
- Do **not** wrap `TorClient` in `Arc::new` — `create_bootstrapped` returns the client already boxed for its runtime type; passing `Arc<TorClient<_>>` where `TorClient<_>` is expected fails.
- Module-level `#![allow(dead_code)]` — Tor code is referenced only under `#[cfg(feature = "tor")]`, clippy flags unused without it.

### 8a. SMP module (crates/nexxus-core/src/smp/mod.rs)

- `SmpEnvelope` relay with Kademlia-style closest-peer selection: `xor_distance(a, b)` = XOR of two `[u8;32]` as `u128`, sort ascending, take `count`.
- `NodeId` must derive `Ord` (for `BTreeMap` routing table): `#[derive(Clone, Copy, PartialEq, Eq, Hash, Ord, PartialOrd, Debug)]`.
- `closest_peers(target, count)`: filter out `target`, map to `(peer_id, distance)`, sort by distance, return peer IDs only.
- Pending-envelope table: `HashMap<envelope_id, (envelope, TTL)>`, `store_then_forward` inserts then returns closest peers for forwarding.
- TTL cleanup: iterate envelopes, drop those past expiry, return surviving count.
- Pure logic — no I/O, compiles to `wasm32` unchanged.

### 8b. Epoch module (crates/nexxus-core/src/epoch.rs)

- `EpochFinalize` verification: committee Ed25519 multi-sig over `epoch_number || merkle_root || total_bytes` (big-endian bytes concatenated).
- `verify_epoch_finalize(finalize, auditors, threshold)` → `EpochVerifyResult { valid, signatures_checked, signatures_valid, quorum_met }`.
- Register auditors as `BTreeSet<[u8; 32]>` of `VerifyingKey::to_bytes()`; skip duplicate pubkeys (count once), skip unregistered pubkeys.
- Signature verification via `Identity::verify(&vk, &msg, &signature)`; `Identity` provides `sign` / `verify` wrapping `ed25519-dalek`.
- `epoch_signing_bytes(epoch_number, merkle_root, total_bytes)` builds the exact bytes the committee signs.
- Pure logic — no I/O, compiles to `wasm32` unchanged.
- In `nexxus-core/src/lib.rs`: add `pub mod smp; pub mod epoch;` to public module list.

### 9. Build, test, clippy
```bash
export PATH="$HOME/build/bin:$PATH"
cargo build --workspace
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
```
- Expect **76** tests passing (57 core + 4 econ + 15 node).
- Clippy must be clean with `-D warnings` on workspace + all-targets.
- `cargo build --features tor` must compile (real `arti-client`, not stub).
- `cargo build -p nexxus-wasm` must compile.

## Pitfalls

- **`bucket_index` returns max 255, not 256.** Bucket count is 256 (indexes 0–255). A test asserting 256 will fail; assert 255 instead.
- **`insert` move-to-front must push the new peer, not the removed old one.** If you `remove(pos)` then `push_front(old_peer)`, the peer's address is never updated on reconnect.
- **Port 0 means OS-assigned.** `listen_addr: "127.0.0.1:0"` does not tell the client the real port. Use `bound_addr()` (captured from `listener.local_addr()` after bind) and poll until `Some` before connecting.
- **`#[allow(unused_imports)]` must be on the same line as the import in clippy 1.99.** A separate `#[allow(...)]` line above a `use` does not suppress the lint; use `#[allow(unused_imports)] use ...;` on one line, or put `#![allow(unused_imports)]` at module top and use full paths (`crate::net::frame::send_frame`).
- **`crate::nexxus_core::` does not resolve.** Use `nexxus_core::` directly (the crate name, not a path from crate root).
- **`hex_encode(&our_id.0)` triggers `needless_borrows_for_generic_args`.** Use `hex_encode(our_id.0)`.
- **`h.update(&hash.0)` triggers `needless_borrows_for_generic_args`.** Use `h.update(hash.0)` for `[u8; 32]` arrays.
- **`arti-client 0.47` `TorClient::create_bootstrapped()` requires `TorClientConfig` argument.** Do not call it with no args; pass `TorClientConfig::default()`.
- **`tor-rtcompat 0.47` exports `PreferredRuntime`, not `TokioRuntime` or `TokioNativeTlsRuntime`.** Use `tor_rtcompat::PreferredRuntime as TokioRuntime` as the generic parameter for `TorClient<T>`.
- **Do not wrap `TorClient` in `Arc::new`.** `create_bootstrapped` already returns a boxed client for its runtime type; `Arc<TorClient<_>>` where `TorClient<_>` is expected fails type matching.
- **`NodeId` must derive `Ord`** before using it as a `BTreeMap` key in the SMP routing table; without it, `BTreeMap<NodeId, _>` won't compile.
- **SMP `closest_peers` must filter out `target` itself** before sorting by XOR distance; otherwise the local node appears in its own neighbor list.
- **Epoch multi-sig skips duplicate pubkeys** (counted once) and unregistered pubkeys (not in auditor `BTreeSet`); only valid signatures from distinct registered auditors count toward quorum.
- **`put_chunk` is sync, not async.** Do not `.await` on `ChunkStore::put_chunk` or `get_chunk`.
- **`X25519_BASEPOINT` must be `pub`** in `payloads.rs` to be reachable from `nexxus-node`.
- **Module-level `#![allow(dead_code)]`** on `net/frame.rs`, `net/routing.rs`, `net/network.rs` — phase code is used by `main.rs` but not by tests, so clippy flags it as dead without the allow.

## Verification checklist

- [ ] `cargo build --workspace` — no errors
- [ ] `cargo test --workspace` — all tests pass (65+)
- [ ] `cargo clippy --workspace --all-targets -- -D warnings` — zero warnings
- [ ] `cargo build --features tor` — compiles (stub OK)
- [ ] `cargo build -p nexxus-wasm` — compiles
- [ ] `git add -A && git commit` — clean working tree
- [ ] Phase marker commit message follows convention: `feat(phaseN): <description>`
