# Process control backend — isolate tests from the real host

Use when a desktop supervisor (guardian) starts/stops a local daemon and its test suite must not touch the host's real systemd units, processes, ports, or data dir.

## The trait (one module, e.g. `process_backend.rs`)

```rust
pub trait ProcessBackend {
    fn start(&self, cfg: &NodeConfig, bin: &str, store: &str, log: &Path) -> Result<(), String>;
    fn stop(&self) -> Result<(), String>;
    fn is_running(&self) -> bool;
    fn main_pid(&self) -> Option<u32>;
}
```

- `SystemdBackend` (production): unit installed → `systemctl --user start/stop/restart <unit>`; otherwise detached spawn. `is_running` → `pgrep -f <pattern>`; `main_pid` → `systemctl --user show -p MainPID --value` (fallback: oldest pgrep match).
- `SpawnBackend` (tests): `Mutex<Option<std::process::Child>>` — `start` spawns and KEEPS the child, `stop` kills that exact PID and waits, `Drop` = kill_on_drop. No pkill, no systemctl, no shared paths.
- Guardian entry points take the backend from outside: `start_nexxusd_with(&dyn ProcessBackend)`; free functions delegate to `&SystemdBackend` for production callers.

## Async hygiene around process control

- Sync work (spawn/stop/systemctl/pgrep/TCP probe, recursive dir copy, state-file writes) called directly inside an async Tauri command runs on the runtime thread and stalls every other command for seconds — wrap it: `tokio::task::spawn_blocking(move || ...).await`.
- With a unit installed, restart = `systemctl --user restart <unit>` (new MainPID, auto-restart semantics). Without a unit, stop by the RECORDED pid (from `main_pid()`), not by a `pkill -f` pattern — patterns can match unrelated cmdlines and the invoking shell itself (bracket trick only fixes self-match, not collateral).

## Isolated test recipe

1. ONE crate-wide env lock (e.g. `node_config::TEST_ENV_LOCK`) taken by EVERY env-mutating test — a per-module `static Mutex` does not serialize across modules in the same test binary.
2. Unique tempdir per test (AtomicU64 counter + process id). Put `HOME`/`NEXXUS_CONFIG_DIR`/`NEXXUS_STORE`/`NEXXUSD_BIN` into it; write the config file with a FREE port from `TcpListener::bind("127.0.0.1:0")` (drop the listener to release the port).
3. **Fail-fast guard before anything else**: if the real API address accepts TCP (`api_tcp_open("127.0.0.1:4010")`), panic immediately — the test must touch nothing on a host with a live node.
4. Stub daemon: `#!/bin/sh` + `exec sleep 300` in the tempdir, mode 0755. Assert: start → `is_running()` && `main_pid().is_some()`; occupied API port → start returns Ok WITHOUT spawning a second process; stop → not running, pid cleared; drop without stop → `/proc/<pid>` gone (kill_on_drop).
5. Tests needing the REAL daemon binary: `#[ignore]` + a dedicated CI step after `cargo build --release --bin <daemon>` (`cargo test --bins -- --ignored <name>`). Never let them into the default `cargo test` path — they stop/restart the production node on a live host.

## Regression fingerprint

A start-flow test that called the production `stop/start` directly stopped the real user unit on every test run — symptom: `Connection refused` on the API immediately after `cargo test`, monitor flipping to Unhealthy. If that symptom appears, the suite lost its isolation: grep the test module for direct `systemctl`/`pkill`/`~/.nexxus` usage.
