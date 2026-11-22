# P2P node hardening checklist (post-external-audit remediation)

Map of audit finding classes to concrete Rust patterns. Each row: what to implement, where, and how to prove it. Owner workflow: per phase run `cargo test --workspace`, `cargo clippy --workspace --all-targets -- -D warnings`, a live smoke, then commit+push; mark the status in the plan file.

| Finding class | Concrete fix | Proof |
|---|---|---|
| Frame-length DoS (NET) | Reject `len > MAX_FRAME_LEN` in `recv_frame` BEFORE `vec![0u8; len]` | Unit test + live: N sockets with `len=0xFFFFFFFF`, VSZ unchanged, listener alive |
| Connection flood (NET-01) | Accept-gate: global `Semaphore` (128), per-IP active≤8 + new≤20/min sliding window (silent drop), `HANDSHAKE_TIMEOUT` on first frame, idle timeout on established conns | Tests: 21st conn/min dropped; silent conn closed after handshake timeout |
| Static session nonce (NET-02) | Random 32-byte nonce per connection in `NodeAnnounce`, in `v3_signing_bytes` both sides; client verifies replies (`Handshake` + `recv_verified_frame`) | Test: frame signed with conn A nonce over conn B → 0x0008 |
| Peer table growth (NET-03) | `max_peers` (AtomicUsize, default 64); announce → dedicated error code when full | Test: cap=2, table full → handshake fails |
| WS resource exhaustion (API-01) | `WebSocketConfig{max_message_size, max_frame_size (1 MiB), accept_unmasked_frames:false}`, `Semaphore` cap on WS conns in accept loop | `scripts/ws_smoke.py`: ping ok, no-auth → -32001, 2 MiB frame → closed |
| Timing leak on token compare | `subtle::ConstantTimeEq::ct_eq` for API token | existing tests green |
| Backup TOCTOU / traversal (BKP-01/02) | fs2 flock (EX backup/swap, SH best-effort verify), `validate_backup_name` + manifest `store_file` plain-name check | Path-traversal probe: `..`, `../../etc` rejected |
| One-phase encryption migration (STR-02) | `migrating` flag commit → re-encrypt → `v1` commit; resume skips chunks that already decrypt | Test: simulated crash mid-migration, reopen → only remaining chunk migrated, all read back |
| Secrets in heap (VLT-01) | `Zeroizing<String>` for mnemonic at all boundaries; `.as_str()` at call sites | compile + existing roundtrip tests |
| Chunk integrity (STR-01) | `put_chunk` verifies SHA-256(data)==hash, refuses overwrite of existing hash | unit test `put_chunk_rejects_hash_mismatch` |
| Wire format integer wrap | Variable-length fields are u16+ (never u8 `as u8` cast on a length — wraps >255); `decode` uses strict UTF-8, not `from_utf8_lossy` | proptest `decode→encode→decode` idempotence catches it (found: ErrorResponse message_len u8) |
| Money/quantity overflow | All i64/u64 money math saturating (`saturating_mul`/`saturating_add`, `i64::try_from(u64).unwrap_or(i64::MAX)`), never `as i64` casts on attacker-influenced u64 | tests at `u64::MAX` / `i64::MAX` assert no wrap-to-negative |
| Single-instance TOCTOU | flock (`try_lock_exclusive`) on a lock file, NOT `create_new` + `remove_file` on stale PID — two processes can both see stale and both create | test: second `acquire_at` fails while first holds; after drop, re-acquire works |
| Snapshot store: lost update across processes | A whole-file snapshot store needs an atomic read-modify-write primitive: `update_store(path, key, \|st\| { ... })` holds the lock across load → mutate → save. A lock around the WRITE alone still loses the other writer's update | two real child processes, same store: without the lock one update is lost, with it both survive |
| Store format versioning + rollback | Envelope = magic + version + payload length + checksum + payload; a payload without the magic is the legacy version and still loads. Migrate = build+validate the new payload → copy the old bytes to `<store>.v1.bak` → atomic replace; any failure leaves the file byte-for-byte unchanged | legacy store upgrades and keeps its data; a broken payload is not migrated and the file is unchanged; a future version is refused; the backup restores v1 by hand |
| Lock ownership decides the lock's lifetime | A lock stored in a struct that is moved into a background thread outlives the "restart" and blocks the next instance. Hold the lifetime guard in the binary's `main`; keep the library's lock an explicit guard the caller takes | restart the daemon against the same store → second start succeeds; a second daemon on the same store exits with a clear error |
| Parallel-test tmp collision | Temp file names in tests must include a random suffix (`rand::random::<u64>()`), not just pid+name — same-ms identical names from two tests collide (redb: "Database already open") | run the suite 5× in a loop, 0 flakes |
| Dependency advisories (DEP-01) | `cargo install cargo-audit --locked`, then `cargo audit`; bump what you can (`arti-client`+all `tor-*` to one version line — they must move together or semver pins conflict), put unfixable transitive advisories in `.cargo/audit.toml` under `[advisories] ignore = [...]` with a one-line justification each, doc in `docs/DEP-01-*.md`; CI runs `cargo audit` | `cargo audit` exits 0 vulns (allowed warnings documented); re-run after every `cargo update -p arti-client` |
| Secrets in git history (DEP-03) | Scan `git log --all -p` with regex for `ghp_[A-Za-z0-9]{30,}`, `github_pat_...`, `[0-9]{9,10}:[A-Za-z0-9_-]{30,}` (TG bot), `sk-...`, `xox...` — record IDs with values `[REDACTED]`. Auditor gets a squash copy: `git archive main | tar -x -C dir && git init && git add -A && git commit` (one commit, no history), then re-scan the copy (must be 0 hits). Owner may instead revoke + filter-repo; record either decision as risk-accepted/open in the doc | Squash copy scan = 0 matches; history scan lists every token ID found |

## Implementation patterns (with pitfalls)

- **Frame length before allocation.** In `recv_frame`, reject `len > MAX_FRAME_LEN` before `vec![0u8; len]`; a `0xFFFFFFFF` header otherwise forces a 4 GiB allocation per connection. Live proof: N sockets send the oversized header, process VSZ unchanged, listener still accepts. *Why:* the length prefix is attacker-controlled; the allocation must not be.
- **Per-connection session nonce.** Random 32-byte nonce per connection via OsRng, carried in `NodeAnnounce`, mixed into `v3_signing_bytes` on BOTH sides. Server verifies inbound frames against the nonce in the peer's announce; client `announce_handshake` returns `Handshake{peer_id, peer_key, our_nonce, peer_nonce}` and verifies replies with `recv_verified_frame` — an unverified reply lets a MITM impersonate. Test: frame signed with conn A's nonce over conn B → bad-signature error code (0x0008).
- **rand 0.8:** `OsRng.fill(...)` needs `RngCore` in scope — `rand::RngCore::fill_bytes(&mut rand::rngs::OsRng, &mut buf)`; bare `OsRng.fill(..)` does not compile without the trait import.
- **Accept-gate rate limits before spawning per-connection tasks:** global `Semaphore` (e.g. 128), per-IP active counter + sliding window of new conns/min (silent drop), timeout on the FIRST frame (handshake timeout), idle timeout on established conns, peer-table cap with a dedicated reject code on announce.
- **`RoutingTable::insert` silently drops when the peer's K-bucket is full** — filling the table to `MAX_PEERS` in a test under-fills it (ids can land in one bucket). Make the cap a runtime field (`AtomicUsize`) and set it low in tests; the cap check must read `len()` over all buckets.
- **WS acceptor (tokio-tungstenite 0.21):** `accept_async_with_config(stream, Some(WebSocketConfig{max_message_size, max_frame_size, accept_unmasked_frames:false, ..Default::default()}))`; `Semaphore` + `try_acquire_owned()` in the accept loop, close immediately on exhaustion. Probe with `scripts/ws_smoke.py`.
- **fs2 0.4 flock:** `try_lock_exclusive`/`try_lock_shared` return `Result<(), TryLockError>` — unify via `.map_err(std::io::Error::other)`. EX for backup/swap, best-effort SH (`lock_file(..).ok()`) for verify. flock is per open-file-description: a second lock on the same file via a NEW fd in the SAME process conflicts, so read-path locks stay best-effort or parallel tests flake.
- **Name validation before `dir.join(name)`:** backup names and manifest `store_file` must be plain file names — reject empty, `/`, `\`, `..`, leading `.`. Validate manifest fields too; the manifest is tamperable data.
- **Two-phase migration:** `migrating` meta flag in its own commit BEFORE re-encrypting, final `v1` AFTER. On startup with `migrating`: skip chunks that already decrypt, encrypt the rest, set final flag. Test: simulated crash mid-migration (flag + one pre-encrypted chunk), reopen → only the remaining chunk counted, all chunks read back.
- **`Zeroizing<String>` boundaries:** mnemonic APIs return `Option<Zeroizing<String>>`; call sites use `.as_str()`/`.as_bytes()`, tests compare via `.as_ref().map(|z| z.as_str())` — `Option<Zeroizing<String>>::as_deref()` yields `&String`, not `&str`.
- **patch `replace_all` duplicates struct-literal anchors** — grep the inserted identifier afterwards and dedupe duplicate field lines. When replacing a handshake fn, delete the old body fully (leftover tail = unreachable code / wrong return type).
- **Property-fuzz every wire parser (proptest as dev-dependency):** random bytes → parse/decode must never panic; `encode→parse` roundtrip must be identity; `decode→encode→decode` must be idempotent; tampered checksum rejected. This is what caught a u8 length field wrapping on >255-byte messages — fixed to u16 + strict UTF-8. Run with ~512 cases per property.
- **Money is integer micro-units — make every multiply saturating.** `rate * gb as i64` wraps negative on `u64::MAX` gb and breaks the anti-loop invariant silently; `i64::try_from(gb).unwrap_or(i64::MAX)` + `saturating_mul` keeps reward/cost non-negative.
- **Single-instance locks use flock, not create_new+remove.** The create/remove pair is a check-then-act race: two processes both see a stale lock, both delete, both create. `try_lock_exclusive` on an opened file is atomic per open-file-description (a second fd in the same process also conflicts — keep the lock object alive for the process lifetime).
- **Lock the sidecar `.lock` file, never the data file.** The data file is replaced by rename, which installs a NEW inode — a lock held on the old inode does not protect the new file, so the lock looks held while writers proceed unserialized.
  *Why:* flock attaches to the open file description; rename swaps the name to a different inode and the lock stays with the unlinked one.
- **Never take the lock twice on one path in the same process.** A second `lock_store()` inside a path that already holds it opens a NEW fd → the flock conflicts → the call blocks forever (deadlock), and the symptom looks like a hung save, not a lock bug.
  *Why:* flock is per open-file-description, so a same-process re-lock on a fresh handle is a genuine conflict.
- **A snapshot store needs the lock around the whole read-modify-write cycle.** Provide `update_store(path, key, f)`: lock → load → `f(&mut state)` → save, with the lock released after the atomic replace. Locking only the write leaves the window open — the second writer read the state before the first write and silently drops it.
- **Version the store format with an envelope, not by editing the payload in place.** magic + version + payload length + checksum + payload; a payload without the magic is the legacy version (it still loads), a version newer than the build is refused rather than misread. The checksum catches payload corruption the old parser accepted silently.
  *Why:* without a length+checksum the only corruption signal is "the parser failed", which also fires on a truncated but otherwise valid file — the two cases need different responses.
- **Migration order that cannot lose the store:** build the new payload → validate it parses → copy the old bytes to `<store>.v1.bak` → atomic replace. Every failure before the replace leaves the original untouched, which IS the rollback; the backup is the manual path back to the old version.
- **Call `FileExt::unlock(&file)`, not `file.unlock()`.** std gained an inherent `File::unlock` in Rust 1.89; on a crate whose `rust-version` is lower, the inherent method wins the method resolution and clippy's `incompatible_msrv` fires.
  *Why:* inherent methods shadow trait methods, so the MSRV break hides behind a trait import that is still in scope.
- **A deterministic multi-process test = re-exec of the test binary + a barrier.** The parent spawns `current_exe()` with `--exact <child-test> --ignored` and a spec in an env var; the child does one cycle, writes a "ready" file, and waits for a "go" file before writing — without the barrier the two children may not overlap and the race test passes by luck.
  *Why:* a sleep-based window is a coin flip on a loaded machine; the barrier makes both children read the state before either writes it.
- **A spawned child test's stdout pollutes the parent and corrupts test-count aggregation.** Send the child's stdout/stderr to `Stdio::null()`; otherwise its own "test result:" line lands in the parent's output and is counted as another target's result, making the suite totals drift between runs.
  *Why:* the parent sums `^test result:` lines to report per-target counts; the child emits the same line.
- **cargo-audit 0.23 config format:** ignores go in `.cargo/audit.toml` as `[advisories]\nignore = ["RUSTSEC-...", ...]` — a top-level `[ignore]` table is a parse error. Justifications belong in a docs file, not the toml.
- **cargo-audit advisories that survive are usually transitive pins:** check `cargo tree -i <crate>` — if the vulnerable crate is reachable only via an optional heavy dep (arti/tor), record the advisory with justification and re-check on each upstream bump instead of fighting semver.

## Live smoke recipe (daemon)

```bash
source ~/build/env.sh
CARGO_TARGET_DIR=$CARGO_TARGET_DIR_<PROJECT> cargo build -p <bin>
NEXXUS_TOR=0 NEXXUS_DATA_DIR=<scratch> nohup $CARGO_TARGET_DIR_<PROJECT>/debug/<bin> &
sleep 3; ss -tln | grep -E '4001|4010'   # both listeners up
python3 <skill>/scripts/ws_smoke.py      # WS: ping / fail-closed / oversize
pkill -x <bin>
```

## Notes

- `cargo test` takes exactly ONE name filter — run one substring per invocation.
- Do not pipe cargo through `head`/`grep` when you need the real exit code; grep patterns are fine for reading results.
- `write_file` refuses to overwrite without a prior `read_file` of the current content — read, merge, retry.
- Flaky parallel tests: before blaming timing, grep the test for shared fixed paths in `temp_dir()` — add a random component. A redb-backed test that copies to a fixed tmp name collides with its sibling test ("Database already open. Cannot acquire lock") only when both run in the same ms; 5 consecutive green runs confirm the fix.
- Two daemons on one data dir: the second must fail with redb's "Database already open" lock error — that is the single-store lock working, not a bug.
- Re-exec'd child tests must write to `Stdio::null()`; their harness output otherwise mixes into the parent's stdout and makes the reported per-target test counts unstable (the child's result line is counted as another target's).
- A `try_lock` on a second handle of the same file inside the SAME process legitimately reports "busy" — that is the proof the lock is exclusive, and it is what makes an in-process second-lock test valid.
