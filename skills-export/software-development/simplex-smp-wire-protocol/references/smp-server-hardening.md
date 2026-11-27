# SMP server engine hardening — topical depth

Patterns proven on simplex-rs server (accept loop, store quotas, TTL/GC, FFI, in-test fuzzing). SKILL.md of `simplex-smp-wire-protocol` carries the always-on rules; this file is the depth.

## Wire-semantics pitfalls

- **XFTP `FPUT offset` is a CHUNK INDEX (u32), not a byte offset.** Validate `offset < MAX_XFTP_CHUNKS`; byte-offset arithmetic (`offset + chunk.len() > size`) rejects legitimate chunk-0 uploads. The uploader sends chunk indices; `FGET` ranges over chunk indices too. Both readings are internally consistent, so the bug only shows as "every upload fails" — a roundtrip test catches it, the compiler never does.
- **Reconnect re-SUB must use `send_only`, never `request`.** A server reply block can contain SOK *and* a pushed MSG; `request()` consumes the whole block and silently drops the MSG. Remember subscriptions across reconnects; re-send them fire-and-forget.
- **Wire-sourced fixed-size arrays: `<[u8; N]>::try_from(slice)?`, never `copy_from_slice`.** `copy_from_slice` panics on a wrong-length remote field (remote DoS). Pair every fix with a negative fuzz test (short/long buffers).
- **Store persist race:** monotonic `revision` + persisted-revision guard under a global persist mutex; write only if `revision > persisted_revision`; never persist on an ERR path (ERR-triggered fsync = DoS).
- **SSRF guard must cover more than RFC1918:** IPv4-mapped IPv6 (normalize then validate as v4), CGNAT 100.64/10, 0.0.0.0/8, 192.0.0.0/24, 198.18/15, 240/4, broadcast, doc ranges, NAT64/Teredo; DNS-resolve → check IP → connect only to the verified SocketAddr.

## Accept loop

- **Per-IP connection cap: decrement on EVERY exit path** — normal disconnect AND thread-spawn failure — or the counter leaks and eventually blocks the whole host. Take the peer IP from `accept()`'s returned `SocketAddr` before any drop branch. Global cap + handshake timeout gate first, per-IP second.
- **Shutdown wake-up:** a watcher thread polls the flag and opens a throwaway connection to the listener's own bound addr (`local_addr()`, never the literal `:0`) so a blocking `accept()` returns. Never fix shutdown with `O_NONBLOCK` — the accepted socket inherits it and every read path starts returning EAGAIN.

## TTL / GC sweep

- **Stamp every entry with load-time when loading a store** (touches live in memory, snapshots on disk do not) — otherwise the first sweep after a restart reaps the entire store.
- **Never reap entries with a live subscriber** (queue subscriber or NTF subscriber). Sweep on a timer in the watcher thread; expose `gc(now)` as a pure function so it is unit-testable without a server.

## FFI / global registries

- **Take-out/reinsert around blocking ops:** `remove` from the global map, drop the lock, run the (possibly long, network-bound) op, reinsert on every path. Holding the global mutex across accept/await/recv serializes every handle in the process on one slow peer. A handle checked out mid-op should read as "busy", not "bad handle".

## Fuzzing wire parsers inside plain `cargo test`

- LCG-mutated seeds (byte flip / insert / remove / swap / truncate) plus pure random garbage, each input run inside `std::panic::catch_unwind(std::panic::AssertUnwindSafe(..))`; assert NO panic across all parsers: commands, broker messages, ratchet messages, store snapshots, agent envelopes, agent links, NTF batches, proxy RFWD handler.
- Do not put a `CatchUnwindSafe` bound on the helper fn (the trait path trips E0405); wrap `AssertUnwindSafe` at the call site.
- Cover both seeds derived from valid frames and fully random buffers; a parser that only ever saw valid input in tests is where the panics hide.

## Integration-test gotchas (this crate)

- A test touching a feature-gated module needs `#[cfg(feature = "...")]` on the test fn itself.
- `HashMap<Vec<u8>, _>::contains_key` takes a slice: `b"id".as_slice()`, not `b"id".to_vec()`.
- Sum ALL `test result:` lines for a suite total; one filtered target's green is not the suite. A `cargo test <filter>` that matches zero tests still exits 0.
- `cargo build --features ffi` is a separate compile surface — clippy and tests must run in BOTH configs.
