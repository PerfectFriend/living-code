# Post-RC1 storage/observability features (roadmap E1/E2) — API contracts

Roadmap source: `docs/plans/2026-11-12-evolution-post-rc1.md` (phases E0–E6). All methods on the local WS API (token auth, one request per connection after `auth`).

## Disk cap

- Env `NEXXUS_MAX_STORE_BYTES` (bytes, 0 = unlimited, default). Applied in `ChunkStore::set_max_store_bytes` at daemon start.
- Guard: `ChunkStore::check_capacity(incoming)` called at the top of `put_chunk` (after the hash check): error if `store_size + incoming > cap`, or `available_space < 2*incoming`.
- `available_space()` walks the store path up to the first EXISTING ancestor before statvfs (tests drop tempdirs while redb holds the fd — see SKILL.md pitfalls).

## Metrics

- WS: `node_metrics` → `{metrics: {…counters…}, peers_scored, prom, store_used_bytes, store_cap_bytes, disk_free_bytes}`. `metrics.por_ok/por_fail` etc. are AtomicU64 counters on `P2pNetwork.metrics`.
- HTTP: `GET /metrics` on the API port, header `Authorization: Bearer <token from ~/.nexxus/api.token>`. Constant-time compare, fail-closed 401 without token. Peek-detection in the accept loop: requests with an `Upgrade:` header go to the WS path untouched. Body: Prometheus text `nexxus_node_*` counters + `nexxus_store_{used,cap,disk_free}_bytes`, `nexxus_store_chunks`. Gauges: `nexxus_peers_connected`, `nexxus_peers_known`, `nexxus_process_rss_bytes` (`/proc/self/statm`, page 4096), `nexxus_uptime_seconds` (from `LocalApi.start_time`), `nexxus_peers_evicted`; counters `nexxus_node_backup_ok`/`nexxus_node_backup_fail` increment in `handle_node_backup`. Live check: `curl -s -H "Authorization: Bearer $(cat ~/.nexxus/api.token)" http://127.0.0.1:4010/metrics | grep nexxus_` (401 without the header).

## Retention (TTL / pin / GC)

- Meta keys: `pin_<hexhash>`, `ttl_exp_<hexhash>` (unix expiry), `onion_only_<hexhash>` (E6 flag).
- API: `node_chunk_pin {hash}` / `node_chunk_unpin {hash}` / `node_chunk_ttl {hash, ttl_secs}` (0 clears) / `node_gc {confirm:true}` → `{deleted}` — GC is bulk-destructive and REQUIRES the confirm flag (POL-01), errors without it, logs `gc.run`.
- Semantics: `get_chunk` returns None for expired unpinned chunks (lazy); `gc_expired(now)` deletes expired+unpinned rows; pin overrides both; explicit delete allowed even when pinned. `hash` param = 64 hex chars (`parse_hash_param`).

## Storage policies (E6) — rules by name prefix

- Meta key `policy:<id>` = JSON `{id, name_prefix, action}`. Actions: `pin` | `ttl:<secs>` | `onion-only` (strictly validated in `ChunkStore::policy_set`; anything else → error). id: 1..64 chars, no `:`; prefix: 1..128 chars.
- API: `node_policy_set {id, name_prefix, action}` / `node_policy_list` / `node_policy_delete {id}` / `node_policy_apply {confirm:true}` → `{applied}` — apply is bulk and REQUIRES confirm (POL-01). `policy_apply(now)` walks `name_list()`, matches `name.starts_with(prefix)`, applies the action to each name's current chunk hash: `pin` → pin_chunk; `ttl:<secs>` → set_chunk_ttl; `onion-only` → set_onion_only(true) + pin_chunk (onion-only chunks are always pinned).
- Unit test `onion_only_flag_roundtrip_and_policy` + `policy_apply_pins_matching_names` in storage.rs; e2e covers set/list/apply(confirm-gate negative first)/delete.

## Onion-only replication (E6)

- Chunk flag meta `onion_only_<hexhash>`; `ChunkStore::{set_onion_only, is_onion_only, onion_only_list}`.
- Enforcement at upload: the vault upload loop (`vault.rs`) SKIPS every routing-table peer for flagged chunks — routing table is TCP-only, so flagged chunks never go to clearnet peers on upload.
- API: `node_chunk_onion_only {hash, on:true}` (also pins), `node_onion_only_list` → `{onion_only:[hex…]}`, `node_replicate_onion` → pushes every flagged chunk to each `.onion` addr of the signed bootstrap list over arti (`P2pNetwork::send_store_chunk_onion`: connect_onion → signed announce handshake → StoreChunk → StoreChunkAck, same as TCP `send_store_chunk`). Returns `{chunks, targets, sent, errors[≤5]}`; fail-closed errors: no tor session (`NEXXUS_TOR=0`), no bootstrap list, or no `.onion` addrs in it. `P2pNetwork::is_onion_addr(addr)` = host part ends with `.onion` (unit test `onion_addr_detection`).


## Name versioning (E2)

- Meta keys: `name:<name>` = current pointer (32-byte hash), `namehist:<name>:<ts_ns:020>` = one history entry per set. The history key MUST be nanoseconds — a seconds key collides when two sets land in the same second and the older entry is silently lost.
- Name rules: non-empty, ≤128 chars, no `:` (meta-key separator) — rejected with an error.
- API: `node_name_set {name, hash}` → `{name, hash, ts_ns}`; `node_name_get {name}` → `{name, hash|null}`; `node_name_history {name}` → `{name, history:[{ts_ns, hash}…]}` sorted ascending; `node_name_list` → `{names:[…]}`.
- Storage methods on `ChunkStore`: `name_set/name_get/name_history/name_list` in `storage.rs`; unit test `name_versioning_history`.
- UI (monitor): panel «Хранилище → Имена» — inputs `#name-key`/`#name-hash`, buttons `#btn-name-set`/`#btn-name-get`/`#btn-name-history`/`#btn-names-refresh`, output `#names-data`; handlers in `main.js` (`nameSet/nameGet/nameHistory/nameList/showNames`).

## Signed accounting export

- `node_econ_export` → `{report, canonical, signature, pubkey}`. `canonical` = `serde_json::to_string(report)`; `signature` = ed25519 over canonical bytes with the node identity (`P2pNetwork::identity()`). Verify: `Identity::verify(&vk, canonical.as_bytes(), &sig)`. Report always contains `disclaimer: "accounting only — not payments, not on-chain settlement"`.

## Export/import bundle (cold backup)

- `node_export_bundle {pin}` → writes `<data>/bundles/bundle-<unix>.json` (mode 0600, tmp+rename). Bundle = vault-encrypted JSON `{kind:"nexxus_export_bundle", version:1, node_id, exported_at_unix, chunk_size, chunks:[{hash,data} hex], meta:[manifest_* entries hex]}`. PIN is the encryption passphrase, wrapped in `Zeroizing`. Expired chunks are NOT exported.
- `node_import_bundle {path, pin, confirm:true}` → path must canonicalize inside `<data>/bundles/`; decrypt (wrong/duress PIN → error); each chunk via `put_chunk` (hash + capacity guard); existing chunks skipped. Returns `{imported_chunks, skipped_existing, meta_restored, bundle_node_id, exported_at_unix}`.
- Tests live in `crates/nexxus-node/src/bundle.rs` (roundtrip, wrong pin, tamper, dup-skip, expired-skip).

## Guardian scheduler pattern (D2 + PoR)

- New periodic task = config field (`por_interval_hours`, default 24, 0=off) in `node_config.rs` (ALL FOUR places: struct+serde default, `Default` impl, `load_from` arm, `save_to` format string) + `last_<task>: Mutex<Option<u64>>` in `GuardianState` + due check with `auto_backup_due(now, last, hours)` in the health loop + `notify_*` in telegram.rs.
- PoR: `node_por` → `{chunk, ok, elapsed_ms, chunks_total}`; `last_por` updated only when `ok`.

## Scheduled self-audit PoR (daemon-side, E2)

- Separate tokio task `por_task` in `main.rs` (NOT the guardian's D2 loop): period from `cfg_or_env(&conf, "por_audit_secs", "NEXXUS_POR_AUDIT_SECS", "21600")` — default 6 h, `0` disables. The task MUST also be awaited in BOTH `tokio::select!` shutdown arms (unix + non-unix), see SKILL.md pitfalls.
- Each tick: `list_chunk_hashes()`, skip when empty, sample up to 64 chunks starting at a rotating offset (`now_secs % len`, so consecutive audits cover different chunks), verify `SHA-256(data) == hash.0` per chunk via `get_chunk`.
- Result: `por_ok`/`por_fail` on `P2pNetwork.metrics` (visible in `node_metrics` and `/metrics`) + one structured event `log_ev!("por.audit", "sampled"=>n, "ok"=>ok, "fail"=>fail)` at level `error` when `fail > 0`, else `info`.
