---
name: tauri-desktop-daemon-supervisor
description: Use when a Tauri desktop app supervises a local Rust daemon.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - tauri
      - desktop
      - rust
      - supervisor
      - guardian
      - telegram
      - systemd
      - websocket
      - json-rpc
    related_skills:
      - tauri-desktop-app-development
      - tauri-desktop-debug
      - python-local-services
      - unattended-service-operations
---

## When to Use

Building or maintaining a Tauri 2.x desktop application that manages the lifecycle of a local Rust daemon process — starting it, checking its health, restarting on failure, and sending notifications about state changes. Use when the desktop app is the entry point that owns the daemon lifecycle, not a passive viewer.

**Scope discipline**: plans and audit reports delivered via Telegram land in `~/Downloads/Telegram Desktop/` and may belong to a DIFFERENT project (other repos, other apps). Before implementing any attached plan, confirm the repository path it targets matches the project you are working in — read the plan's header/repo line first. Implementing a foreign plan wastes the whole phase.

---

# Tauri Desktop Daemon Supervisor (Гардиан)

**Core Principle**: Десктоп-монитор запускается **ПЕРЕД** démonом, сам поднимает его, мониторит здоровье и автоперезапускает при падении. Монитор — ангел-хранитель ноды, а не пассивный зритель.

---

## Mandatory Workflow

### 0. Tauri 2.x API Porting Notes

| Tauri 1.x pattern | Tauri 2.x equivalent | Notes |
|-------------------|----------------------|-------|
| `app.get_window("main")` | `app.get_webview_window("main")` | `get_window()` doesn't exist in Tauri 2.x |
| `tokio::spawn(...)` in `setup()` | `tauri::async_runtime::spawn(...)` | raw `tokio::spawn` panics "no reactor running" in setup; Tauri's async runtime IS initialized by setup time — prefer it over `std::thread::spawn` + `Runtime::block_on()` |
| `SystemTray::new().with_menu(menu)` + `.on_system_tray_event()` (1.x) | Programmatic tray in `setup()`: `TrayIconBuilder::with_id(..).icon(tauri::include_image!(..)).tooltip(..).menu(&menu).show_menu_on_left_click(false).on_menu_event(..).on_tray_icon_event(..).build(app)?` | `on_menu_event` dispatches by `event.id().as_ref()`; `on_tray_icon_event` matches `TrayIconEvent::Click { button: MouseButton::Left, button_state: MouseButtonState::Up, .. }` for open-dashboard on left click; no `tray` section in tauri.conf.json needed |
| `derive(Default)` on enum | `#[default]` on one variant required | `#[derive(Default)]` on enum with no `#[default]` variant is E0665 compile error |
| `futures_util::{SinkExt, StreamExt}` | Must add `futures-util` to Cargo.toml | Not transitive — must declare explicitly |
| `tokio_tungstenite::connect_async` | Must add `tokio-tungstenite` to Cargo.toml | Not transitive — must declare explicitly |
| `url::Url` | Must add `url` to Cargo.toml | Not transitive — must declare explicitly |
| `.run(generate_context!())` | `.build(generate_context!)?` → `app.run(\|_, event\| { ... })` | Required to intercept `RunEvent::ExitRequested`. `App::run` returns `!` — it must be the last statement, so it cannot be chained into `.and_then(...)`; assign `let app = ...build(...)?` first |
| — | `RunEvent::ExitRequested { api, .. } => api.prevent_exit()` | A tray-only app must survive the dashboard window closing: without this the last-window-closed ends the event loop, the process exits 0, and systemd `Restart=on-failure` never resurrects it |

**Why**: Tauri 2.x splits the builder API across multiple methods; raw `tokio::spawn` inside `setup()` fails with "no reactor running" — use `tauri::async_runtime::spawn`, whose reactor is ready by setup time.

### 1. Architecture Decision (Before Writing Code)

Decide the supervision model:

| Model | When to Use | Responsibility |
|-------|-------------|----------------|
| Passive monitor | Daemon started externally (systemd, user launch) | Desktop only reads API, never starts/stops daemon |
| Guardian supervisor | Desktop starts daemon, watches health, restarts on failure | Desktop owns daemon lifecycle |

This session uses **Guardian supervisor**. The desktop app is the entry point; nexxusd is a child dependency.

---

### 2. Guardian Lifecycle Implementation

#### Step 1: State Machine

Define supervision states in Rust:

```rust
enum GuardianState {
    Stopped,      // Monitor running, daemon not started
    Starting,     // Daemon launching, waiting for API readiness
    Running,      // Daemon healthy, API responding
    Unhealthy,    // API not responding after N failed checks
    Restarting,   // Auto-restart in progress
}
```

**Why**: State machine makes UI binding and Telegram notification logic explicit and testable.

#### Step 2: Daemon Start with API Readiness Wait

Start nexxusd as a child process, then poll the WebSocket API until it responds:

```rust
// Pseudocode pattern — spawn with the child's output captured (recipe in the reference).
let child = Command::new(DAEMON_PATH).arg(STORE_PATH).spawn()?;
let pid = child.id();
std::mem::forget(child); // detach so daemon outlives monitor

let mut waited = 0;
while waited < 30 {
    sleep(Duration::from_secs(1)).await;
    waited += 1;
    if api_client.request("node_status", json!({})).await.is_ok() {
        // API ready
        break;
    }
}
```

**Pitfall**: `pgrep -x nexxusd` misses processes launched by full path. Use `pgrep -f "nexxusd.*store.redb"` to match by args.

**Pitfall**: Don't skip the readiness wait — the daemon binds ports gradually; probing immediately returns `Connection refused` even though the process exists. But a wait that never succeeds is a daemon-side ordering fault (next subsection), not a reason to lengthen the timeout.

#### Step 3: The Daemon Must Bind Before It Blocks

The supervisor's readiness wait can only *observe* the daemon's startup order — it cannot fix it. If the daemon awaits a slow external dependency (network/Tor bootstrap, directory sync, key generation, a remote handshake) **before** spawning its listener tasks, the port stays closed for the whole bootstrap and every client sees "connection refused" for seconds to minutes.

**Rule**: in the daemon, spawn the listener tasks first, then do slow init in a background task that publishes its status through an API method. A listener that exists but reports "not ready" is diagnosable; no listener gives every client the same opaque refusal whether the daemon is booting, crashed, or never started.

**Pitfall**: a long readiness timeout *hides* this fault — the supervisor looks patient while the daemon is unreachable for everyone. Wait seconds, not minutes; when the wait expires, read the daemon's log and check `ss -tln` for its port before touching supervisor code.

**Pitfall**: never discard the daemon's output. `Stdio::null()` on the child's stdout/stderr destroys the evidence, and if the daemon's own `logs` command reads a file, that file is never created. Redirect both streams into the daemon's log file (append mode) and point the daemon's log-path env var at the same path.

Symptom→cause table, the spawn snippet, and the `KillMode` pairing: `references/daemon-startup-ordering.md`.

---

### 3. Health Monitoring Loop

Background tokio task that polls the daemon API periodically:

```rust
loop {
    let healthy = guardian.check_health().await;
    if !healthy {
        let state = guardian.state().await;
        if state == GuardianState::Unhealthy {
            guardian.restart_nexxusd().await;
        }
    }
    sleep(Duration::from_secs(HEALTH_CHECK_INTERVAL_SECS)).await;
}
```

**Rules:**
- Health check interval: 10 seconds (configurable)
- Failed check threshold before restart: 3 consecutive failures
- On unhealthy: send Telegram notification, then attempt auto-restart
- On restart success: send Telegram notification
- On restart failure: send Telegram notification with error
- Spawn the health loop **exactly once** (in `setup()`); a toggle command must only flip an enabled flag — spawning per toggle stacks duplicate pollers and duplicate Telegram notification streams
- **Transition-only alerts**: send "unhealthy" only when `prev_state` was healthy/restarting; notifying on every failed poll spams one message per interval (10 s)
- Report functional activation (e.g. onion address appears) by comparing the field to its previous value; ignore "unknown"/"disabled" placeholders
- Heartbeat via tick counter (`ticks * interval >= HEARTBEAT_INTERVAL`, reset on send) — no extra timer task

**Scheduled duties (auto-backup, scheduled PoR, any future cron-like task) — the one pattern:** keep a `last_<task>` timestamp field on the guardian state, add a `<task>_due(now)` predicate reading the interval from config (`0` disables), invoke the duty **inside the existing heartbeat loop** (never spawn a second timer), and **stamp `last_<task>` BEFORE the attempt, regardless of the outcome**. Report outcome through a dedicated Telegram notify fn (✅/❌ + the payload, e.g. backup name or PoR chunk count).
*Why:* a second spawned loop stacks duplicate pollers (the same rule as the health loop above); stamping only on success makes a failing duty re-fire on EVERY tick — with a 10 s heartbeat the PoR reported «ПРОВАЛЕН» every 10 s and the daemon copied the whole store every 10 s. Stamp first, then attempt, then report the outcome; the interval, not the failure, decides when to retry.
*Corollary:* the duty's own result must not be derived from a stale timestamp — read the due-check against the freshly stamped value, or the duty is due again on the very next tick.

*Persistence:* an in-memory `last_<task>` resets when the MONITOR process restarts and the duty fires immediately on boot. Persist it in a small JSON file in the daemon data dir (e.g. `monitor-state.json`), created with mode 0600 via `OpenOptionsExt::mode` (plain `fs::write` is 0644), written atomically (tmp file + `rename`), loaded when the guardian state is constructed, and saved after every stamp in the heartbeat loop.

**Never hold the state lock across an `.await`.** The guardian's state mutex must not stay locked while a notification is sent: `notify_*()` performs an HTTP call to Telegram, and with a 10 s heartbeat the lock is held for the whole call — every `guardian_status` reader blocks and the UI freezes. Commit the new state, **release the lock, then notify** (a helper like `set_state_and_notify()` that stores the state and returns before the notification keeps all call sites consistent). Test it: assert the lock is acquirable while a notification is in flight, and add a negative-control test that the OLD pattern (lock held across the await) would fail — a test that only exercises the new code passes for the wrong reason.
*Why:* the lock protects a memory value, not a network call; holding it across an await converts a slow remote endpoint into a global stall.

**Hand-rolled key=value config (`node_config.rs`) is NOT serde** — adding a field means touching parser, writer, the default, AND the save→load roundtrip test in the same commit. A missing parser branch silently drops the key on load, so the roundtrip test is what actually proves the field works.
*Why:* there is no derive that keeps the two sides in sync; the test is the only invariant that catches a one-sided edit.

### 3.1 Process control backend — the daemon behind a trait, so tests never touch the real host

- Define ONE `trait ProcessBackend { fn start(&self, cfg, bin, store, log) -> Result<(), String>; fn stop(&self) -> Result<(), String>; fn is_running(&self) -> bool; fn main_pid(&self) -> Option<u32>; }`. Two impls:
  - `SystemdBackend` (production): unit installed → `systemctl --user start/stop/restart <unit>`; otherwise spawn detached. `is_running` via `pgrep -f <pattern>`; `main_pid` via `systemctl --user show -p MainPID --value` (fallback: oldest pgrep match).
  - `SpawnBackend` (tests): holds ONLY its own `std::process::Child` in a `Mutex<Option<Child>>` — `stop()` kills that exact PID, `Drop` is kill_on_drop. No pkill, no systemctl, no shared paths.
- The guardian takes the backend from outside (`start_nexxusd_with(&dyn ProcessBackend)` etc.); production call sites pass `&SystemdBackend`.
- Test recipe: tempdir for `HOME`/`NEXXUS_CONFIG_DIR`/`NEXXUS_STORE`/`NEXXUSD_BIN` under ONE crate-wide env lock (a per-module Mutex does NOT serialize across modules); free port via `TcpListener::bind("127.0.0.1:0")` written into the tempdir config; **fail-fast guard**: if the real API address accepts TCP before the test starts, panic immediately — touch nothing. Stub daemon = `#!/bin/sh` + `exec sleep 300` in the tempdir; assert start → `is_running()` + `main_pid().is_some()` → stop → not running → drop → `/proc/<pid>` gone.
- Tests needing the REAL binary: `#[ignore]` + a dedicated CI step after building the daemon.
- Recipe with the trait skeleton and the full isolated test: `references/process-backend-isolation.md`.

---

### 4. Tauri Commands for Guardian

Expose lifecycle operations to the frontend via `#[command]`:

| Command | Purpose |
|---------|---------|
| `guardian_start_node` | Start nexxusd via guardian, wait for API readiness |
| `guardian_restart_node` | Kill and restart nexxusd |
| `guardian_stop_node` | Stop nexxusd |
| `guardian_check_health` | Manual health probe |
| `guardian_status` | Return current state + health info for frontend |
| `guardian_toggle_monitor` | Enable/disable background health polling |
| `tg_send_test` | Send test Telegram message |

**Pitfall**: Every async command function needs `#[command]` attribute. Without it, `tauri::generate_handler![]` won't find it and frontend `invoke()` fails silently.

**Pitfall**: `.map_err()` must be chained **after** `.await`, not on the raw future: `.await.map_err(|e| e.to_string())`. Calling `.map_err()` on a `Future` without `await` is a compile error.

---

### 5. Telegram Bot Integration

Use `reqwest` with JSON feature to call Telegram Bot API:

```rust
#[derive(Clone)]
pub struct TelegramBot {
    client: Client,
    token: Option<String>,
    chat_id: Option<String>,
}
```

**Configuration via environment variables:**
- `NEXXUS_TG_BOT_TOKEN` — token from @BotFather
- `NEXXUS_TG_CHAT_ID` — chat ID from @userinfobot

**If not configured**: All notification methods return `Ok(())` silently — app works in offline mode.

**Notification events:**
| Event | Message | When |
|-------|---------|------|
| monitor_started | "🛡️ NeXXus Guardian запущен" | App launches |
| node_starting | "🔄 Запуск nexxusd..." | Beginning daemon start |
| node_started | "✅ nexxusd запущен" | API ready |
| node_start_failed | "❌ Ошибка запуска nexxusd" | Start failed |
| node_unhealthy | "⚠️ nexxusd не отвечает" | Health check failed N times |
| node_restarting | "🔄 Автоперезапуск nexxusd" | Before restart attempt |
| node_restarted | "✅ nexxusd перезапущен и отвечает" | After successful restart |
| heartbeat | "💓 NeXXus Heartbeat" | Periodic status report |
| monitor_stopped | "🛑 NeXXus Guardian остановлен" | App exits |

**Error hygiene — the token must never appear in an error string.** reqwest errors embed the request URL, and the Bot API URL embeds the token (`/bot<token>/...`). Map every bot-call error with `e.without_url()` (`format!("...: {}", e.without_url())`), never `{e}`. Test: keep the API base URL in a struct field (default `https://api.telegram.org`), point it at a closed port (`http://127.0.0.1:1`) with a sentinel token, and assert the returned error contains neither the token nor `bot<token>`.

**Secret files: 0600 at creation, checked at load.** Never `File::create` + `chmod` afterwards — between the two calls the file is world-readable. Create with `OpenOptionsExt::mode(0o600)` on unix (config rewrites: tmp file with that mode + atomic `rename`). On load, check `metadata().permissions().mode() & 0o077` and `eprintln!` a warning naming the FILE (never the token) if wider than 0600. Reading an external tool's secrets file as a fallback is acceptable if the code comments why that path exists; the value is never logged or committed.

**Pitfall**: Structure `TelegramBot` must derive `Clone` if stored behind `Arc<Mutex<Option<TelegramBot>>>` and cloned for `get_bot()`. Without `#[derive(Clone)]`, `Arc::new(bot.clone())` fails.

---

### 6. Frontend Guardian UI

#### Layout
Add a Guardian panel to the dashboard with:
- State badge (Running/Starting/Unhealthy/Restarting/Stopped) with color coding
- Node ID (truncated)
- Uptime formatted as `Xч Yм Zs`
- Peer count
- Failed check count
- Telegram status (configured/not)
- Log of startup stages (time-stamped)
- Control buttons: Start, Restart, Stop, Toggle Monitoring, Test Telegram

#### Behavior
- On `DOMContentLoaded`: call `guardian_status()` and `guardian_check_health()`
- Auto-refresh every 5 seconds includes guardian status
- Buttons call `invoke('guardian_start_node')`, etc.
- Error from `guardian_check_health` may contain JSON string — parse it to extract state data

---

### 7. systemd Service for Unattended Operation

Create a user systemd unit so the monitor survives reboots and runs without a user session:

```ini
[Unit]
Description=NeXXus Node Monitor (Guardian)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
# User=<имя пользователя> — подставляется при установке; в трекаемых шаблонах
# не должно быть домашнего каталога машины сборки (гейт: git grep <user> по коду пуст).
Environment="WAYLAND_DISPLAY=wayland-0"
ExecStart=%h/.local/bin/nexxus-desktop
# Token never in the unit: TelegramBot::new() reads env first, falls back to a 0600 secrets file
Restart=on-failure
RestartSec=5
# The supervisor spawns the daemon as its own child: the unit's default
# KillMode=control-group would kill the daemon whenever the supervisor stops
# or restarts. KillMode=process signals only the supervisor.
KillMode=process

[Install]
WantedBy=graphical-session.target
```

**Token & restart policy**: never embed `NEXXUS_TG_BOT_TOKEN` in the unit or any tracked config — `TelegramBot::new()` reads the env var first, then falls back to a 0600 secrets file (e.g. `$HOME/.hermes/secrets/<bot>_token`), trimming whitespace and never logging the value; use `Restart=on-failure`, because a guardian has a deliberate full-shutdown tray action (`exit(0)`) that `Restart=always` would resurrect.

**Child-daemon lifetime**: when the supervisor spawns the daemon as its own child, the unit's default `KillMode=control-group` kills the daemon along with the supervisor on every stop or restart. Set `KillMode=process` so only the supervisor is signalled — the supervisor's own restart logic then governs the daemon's fate, which is what "the daemon outlives the monitor" means.

**Install:**
```bash
cp deploy/systemd/nexxus-monitor.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now nexxus-monitor.service
```

### 7.1 Generating the daemon's user unit from config (app-side unit writer)

When the dashboard renders a unit file from editable config values (`node_unit.rs::render_unit`), those values are untrusted input to the unit parser — treat them as injection surface:

- `render_unit` returns `Result`: a control char (incl. `\n`) in ANY config value → `Err`, the unit is not written. Never "sanitize by stripping" — reject.
- Escape inside quotes: `\`→`\\`, `"`→`\"`, `%`→`%%` (systemd specifiers `%h`/`%i` expand), `$`→`$$` (ExecStart shell expansion). Quote every path in `ExecStart=`/`WorkingDirectory=`.
- Env var names whitelisted: project prefix + `[A-Z0-9_]*` (`NEXXUS_...`) — anything else → `Err`.
- Hardening directives always emitted: `NoNewPrivileges=yes`, `PrivateTmp=yes`, `TimeoutStopSec=30`, `StartLimitIntervalSec=300`, `StartLimitBurst=5`.
- Never interpolate a build-host path (`/home/<user>/...`) into a generated unit — resolve binary/store through the single path resolver (pitfall table below) so the unit is machine-independent.
- Tests, written RED first: (1) a config value containing a newline plus `ExecStartPre=/bin/sh ...` must make render fail or yield a unit with exactly one `ExecStart=` and no injected directive; (2) `%h`/`$HOME` must appear escaped (`%%h`, `$$HOME`); (3) property test over ~10k arbitrary strings: render either errors, or the unit has exactly one `ExecStart=` and every non-empty line's directive is in `ALLOWED_UNIT_DIRECTIVES`. Recipe: `references/unit-file-generation.md`.

---

### 8. Desktop Shortcut

The `.desktop` file launches the monitor first; the monitor starts the daemon:

```ini
[Desktop Entry]
Name=NeXXus Node Monitor
Exec=/path/to/launch-script
Icon=nexxus-desktop
Terminal=false
Type=Application
Actions=Show;Quit

[Desktop Action Show]
Name=Показать панель управления
Exec=/path/to/nexxus-desktop

[Desktop Action Quit]
Name=Выход
Exec=pkill -f nexxus-desktop
```

Install steps:
1. Copy `.desktop` to `~/.local/share/applications/`
2. `chmod +x` it
3. `update-desktop-database ~/.local/share/applications/`
4. Copy icon SVG to `~/.local/share/icons/hicolor/scalable/apps/` and PNGs to `~/.local/share/icons/hicolor/64x64/apps/` and `128x128/apps/` (same basename as `Icon=`)
5. `gtk-update-icon-cache ~/.local/share/icons/hicolor/` (KDE picks up new theme files on its own; drop a stale `~/.cache/icon-*.cache` if the old icon persists)

**Icon distribution rule**: `Icon=` must name a theme file you regenerated — the DE never reads your bundle icons directly, it resolves the theme name. Change the design only after all four artifacts (in-app image, bundle PNG/SVG set, installed theme files, `.desktop` `Icon=` name) are updated together, otherwise the tray keeps the previous artwork.

**Pitfall**: Add `Actions=Show;Quit` in the main block — without it, `desktop-file-validate` reports "action group exists but no matching action" errors and the actions don't appear in context menus.

**Pitfall**: Use `Icon=nexxus-desktop` (theme name), not a full path — the icon lookup fails otherwise.

**Pitfall**: The `.desktop` Exec must point to the **current built binary**, not a stale copy in `~/.local/bin/`. Copy the new binary after every `cargo tauri build`.

**Pitfall**: In the launch script, use `exec "$DESKTOP"` instead of `wait $DESKTOP_PID` — `wait` blocks the shell and the desktop environment may kill the launcher before the app starts.

### 9. Guardian-First Installation & Full Control Panel

When the monitor becomes the daemon's **only** entry point (install → onboard → operate), the ordering is fixed:

1. **Monitor first, standalone.** The monitor's own installer drops the binary, the `.desktop` entry, the icon theme files and the user unit (`systemctl --user enable --now`), and the monitor must boot and render its dashboard with **no daemon installed**. Never gate the monitor's startup on the daemon existing.
2. **Daemon installed from the dashboard.** The dashboard owns the daemon's install (binary path, unit file, store path) and the first-run onboarding — not a separate manual script the user has to run first.
3. **Onboarding is a state machine, not a form.** Steps have IDs, preconditions and persisted progress (e.g. `~/.nexxus/onboarding.json`), so a crash or reboot resumes instead of restarting.

**Inventory the daemon's entire interface surface before designing the panel.** Enumerate, then pin each name into the panel's contract:
- every CLI subcommand and its flags (`<bin> --help` plus the arg-parser source),
- every JSON-RPC method the local API answers (method string, params, response fields),
- every environment variable the daemon reads, with default and effect.

A panel that covers "most" of the surface leaves the uncovered knobs invisible — users then hand-edit config files and drift from what the UI shows. Enumerate first, then decide for each knob: exposed as a control, exposed as an editable field, or deliberately hidden (with the reason).

**Secret material crossing the monitor→daemon boundary.** A mnemonic handed to a child process via `Command::arg(...)` is readable by every user on the box through `ps` and `/proc/<pid>/cmdline` — pass it through the environment and have the daemon read it from there. Treat it as show-once: the daemon exports it only when the request carries an explicit confirmation flag, the dashboard renders it once per explicit user action (never on page load), and it never reaches a log line.

**Changing identity is an explicit, informed action.** Re-importing a mnemonic over an existing store changes the node identity and every address derived from it. Default to refuse; when the user asks, show old and new identity side by side and require a second confirmation.

**Pitfall**: A white-screen investigation usually needs the window visible to read the webview's error text. Flip `visible: true` in `tauri.conf.json` **temporarily** — `setup()` hides the window anyway — and set it back to `false` before shipping, or the window flashes on every launch.

---

## References

- `references/tauri-2x-api-migration.md` — detailed Tauri 2.x API differences from 1.x: window access, async runtime in setup, tray configuration, enum Default derive, WebSocket cargo deps, config schema constraints.
- `references/nexxus-daemon-interface.md` — full control surface of the NeXXus Rust daemon (CLI commands, 15 JSON-RPC methods, 8 env vars, on-disk paths, response shapes, identity/econ invariants) — the inventory to consult before designing or extending a control panel.
- `references/daemon-startup-ordering.md` — the daemon-side startup contract: bind listeners before slow bootstrap, capture child stderr into the daemon's own log file, and the symptom→cause table for "process alive but no ports".
- `references/unit-file-generation.md` — safe systemd unit rendering from untrusted config: escaping table, env-key whitelist, hardening defaults, injection + property tests, single path resolver, CSP rule, verify-before-done gate.
- `references/process-backend-isolation.md` — `ProcessBackend` trait with Systemd/Spawn impls, the isolated start/stop test recipe (tempdir, free port, env lock, fail-fast port guard), and the `#[ignore]` policy for tests that need the real daemon binary.

---

## Pitfalls Encountered (Never Repeat)

| Pitfall | Root Cause | Prevention |
|---------|------------|------------|
| `TelegramBot` not `Clone` | `Arc::new(bot.clone())` requires `Clone` on the inner type | Add `#[derive(Clone)]` to `TelegramBot` |
| `.map_err` on unfutured future | Calling `.map_err()` before `.await` | Always `.await.map_err(...)` |
| Missing `#[command]` on Tauri command | `generate_handler!` can't find the function | Add `#[command]` to every async command |
| CSP blocks WebSocket to local API | `security.csp` lacks `connect-src` for `ws://127.0.0.1:4010` | Add `connect-src 'self' ws://127.0.0.1:4010` to `tauri.conf.json` |
| `pgrep -x` misses full-path process | Process name differs from binary name | Use `pgrep -f "pattern.*args"` |
| Daemon not ready when API probed | Ports bind asynchronously | Poll API with retry loop (up to 30s). If the wait expires, the fault is the daemon's startup ordering (Step 3), not the wait — check `ss -tln` for the daemon's port |
| Supervisor exits 0 seconds after start under systemd | Tauri ends the event loop when the last window closes → `RunEvent::ExitRequested` → clean exit, which `Restart=on-failure` ignores | `.build(ctx)?` + `app.run(\|_, ev\| if let RunEvent::ExitRequested { api, .. } = ev { api.prevent_exit(); })`; `App::run` returns `!` so it cannot be chained |
| Daemon's own `logs` command finds no file | Supervisor spawned the child with `Stdio::null()`, so nothing ever reached the log path | Redirect child stdout/stderr into the log file (append) and set the daemon's log-path env var to the same path |
| Daemon up but no ports, and a second supervisor instance exists | The second instance holds the store lock; the daemon cannot initialise and silently serves nothing | Enumerate both levels before diagnosing a port fault: `pgrep -af 'release/<supervisor>'` and `pgrep -af 'release/<daemon>'`; kill the orphan first |
| Production restart needs approval, so the fix cannot be shown live | Verification was deferred to the user instead of being performed | Run the new binary against a scratch store/port and assert the real sockets — that is a different action from the blocked restart, not a disguised retry of it |
| Stale binary in ~/.local/bin/ | `cargo tauri build` output not copied | `cp target/release/nexxus-desktop ~/.local/bin/` after build |
| Shared CARGO_TARGET_DIR wiped by another project's build | Old binaries vanish (nexxusd "No such file"), monitor can't start node → dashboard shows «connection refused» | Give each project an isolated target dir (e.g. `cargo-target-nexxus/`); monitor's NEXXUSD_BIN path and systemd unit ExecStart must point there |
| Tauri window shows white page + "Could not connect to localhost: Connection refused" | `custom-protocol` feature missing → tauri-build sets `cfg(dev)` even in release → app loads `devUrl` (http://localhost:1420) instead of bundled assets | Add `[features] default = ["custom-protocol"]` + `custom-protocol = ["tauri/custom-protocol"]` to the app Cargo.toml; verify: no `cargo:rustc-cfg=dev` in the build log |
| Diagnosing "Connection refused" in a webview | Page load fails before any app code runs | Run the binary with `G_MESSAGES_DEBUG=all`: `px_manager_get_proxies_sync: url=...` prints the exact URL being loaded |
| Tray shows a foreign/old icon design | The DE renders the icon it resolves from the icon theme by the `.desktop` `Icon=` name — a stale `~/.local/share/icons/hicolor/<name>.svg`/png wins over the app's own `include_image!` | Regenerate all four artifacts together: `src-tauri/icons/tray-icon.png` (in-app), bundle `icons/icon-*.png` + `icons/icon.svg`, the installed theme files (scalable + 64x64 + 128x128), then refresh the icon cache |
| `.desktop` action fails silently | `Exec=` (including Desktop Actions) still points to the previous build-output path | Repoint every `Exec=` to the current binary whenever the output dir changes; verify by running the exact Exec line |
| `.desktop` category invalid | `Network` rejected by Tauri bundler | Use `Utility` |
| `.desktop` actions invalid | Missing `Actions=Show;Quit` key | Add `Actions=Show;Quit` in Desktop Entry block |
| `.desktop` Exec hangs | `wait $PID` blocks desktop environment | Use `exec "$DESKTOP"` instead of `wait` |
| `get_window()` doesn't exist | Tauri 2.x renamed to `get_webview_window()` | Use `get_webview_window("main")` everywhere |
| `tokio::spawn` panics in setup | No Tokio reactor in `setup()` closure | `std::thread::spawn` + `Runtime::block_on()` |
| `#[derive(Default)]` on enum fails | No `#[default]` variant marked | Add `#[default]` to one enum variant |
| Wayland display not set | `DISPLAY` empty on KDE/GNOME | `export WAYLAND_DISPLAY=wayland-0` or auto-detect |
| Window hidden by default | Tauri doesn't call `show()` automatically | `window.show()` + `window.set_focus()` in `setup()` |
| `tauri.conf.json` unknown properties | Schema rejects extra keys | Remove `bundle.macOS.*`, `bundle.deb`, top-level `description`/`author`/`tray` |
| Tray icon not found | Full path in `Icon=` instead of theme name | Use `Icon=nexxus-desktop` + install SVG to icon theme |
| `include_image!("icons/x.png")` fails to build | Macro resolves relative to the **package root** (Cargo.toml dir), not the source file's dir | With sources in `src-tauri/`, write `include_image!("src-tauri/icons/tray-icon.png")` |
| Guardian restarts after user-driven full shutdown | systemd `Restart=always` restarts on clean `exit(0)` | `Restart=on-failure` in the user unit |
| Tray icon renders as outline only / wrong shape | `ImageDraw.polygon(..., width=..)` may skip the fill; a hand-computed vertex typo degenerates the polygon | Generate icons with a script: fill-only polygon + separate `d.line` outline (both angle terms must match), then assert inside/outside/center pixel colors before saving |
| Duplicate Telegram alerts every poll interval | health loop notifies on every failed poll | transition-only: notify when `prev_state` differs (see Health Monitoring Loop rules) |
| UI freezes while Telegram is unreachable | the guardian state mutex was held across the notification's `.await` — every state reader blocked for the duration of the HTTP call | commit state → release lock → notify (`set_state_and_notify()`); test that the lock is free during the notification |
| Scheduled duty re-fires every heartbeat tick | `last_<task>` was stamped only on success, so a failing duty stayed due forever (10 s PoR spam, a full store copy every 10 s) | stamp `last_<task>` BEFORE the attempt, regardless of outcome |
| Missing WebSocket cargo deps | `futures-util`, `tokio-tungstenite`, `url` not declared | Add all three explicitly to `Cargo.toml` |
| Sidecar service path assumptions | `/opt/...` needs a sudo password the agent cannot type; system python is PEP-668/uv-managed | Put sidecars under a user-writable dir (`~/.w420/<svc>/` with its own `.venv`), config in `~/.w420/<svc>.json` (`dir`/`python`/`port`), token in `~/.w420/<svc>.env`; spawn with `Command::new(python).arg("-m").arg(module).current_dir(dir)` + env token, then poll `GET /health` until ready before marking Running |
| Seed phrase visible in `ps` | Passed to a child process as a command-line argument — readable via `ps` and `/proc/<pid>/cmdline` by any local user | Pass it through the process environment and read it there; never as an argv element |
| Panel exposes only part of the daemon's knobs | Interface surface (CLI commands, RPC methods, env vars) never enumerated before the UI was designed | Grep the real names first (CLI help, RPC dispatch table, `env::var` call sites) and pin each one into the panel contract — coverage gaps become invisible hand-edits later |
| Identity silently changed by mnemonic re-import | Re-import over an existing store would swap the node identity — and the store encryption key derives from the same BIP39 seed, so every chunk would become undecryptable | `import_mnemonic` REFUSES a different seed on an initialized store (compares derived seeds); identical seed returns `already` with the same node_id. Restore path is `nexxusd init --mnemonic` / `node_seed_restore` on a FRESH store only |
| Window flashes on every launch | `visible: true` left in `tauri.conf.json` after white-screen debugging, while `setup()` also hides the window | Keep `visible: false` in shipped config; toggle it only for the duration of a rendering investigation |
| UI buttons do nothing while the backend is alive | The release binary embeds `frontendDist` at `cargo build` time — running `npm run build` afterwards leaves the OLD JS inside the running binary, so no event handlers are attached | Build order for any UI change: `npm run build` → `cargo build --release` → restart the app. Verify freshness by mtime (binary ≥ `src-tauri/gen/assets/*`), NOT by `strings` — release assets are compressed, only Rust symbols like `*_cmd` names appear in strings |
| `pkill -f` / `pgrep -f` kills the invoking shell | A pattern passed as a literal argv matches the shell's own cmdline | Bracket trick: `pkill -f "nexxus[d]"` — the regex cannot match its own literal text |
| Generated unit interpolated raw config values | A config field containing a newline + `ExecStartPre=...` wrote attacker-chosen directives into the unit; `%h`/`$HOME` expanded at runtime | Unit renderer returns `Result`; control chars → `Err`; escape `\ " % $`; whitelist env names; quote all paths; property-test the renderer (`references/unit-file-generation.md`) |
| Daemon paths computed independently in guardian, unit writer, and api client | Each module drifted: the unit pointed at a build-host `/home/<user>/...` path that does not exist on any other machine | ONE resolver module (`paths.rs`) with env overrides (`NEXXUSD_BIN`, `NEXXUS_STORE`, `NEXXUS_DATA_DIR`, `NEXXUS_CONFIG_DIR`, `NEXXUS_LOG_FILE`, `NEXXUS_API_TOKEN_FILE`); every consumer calls it; grep the crate for `.nexxus` / `/home/` before adding any path |
| `validate()` only checked "non-empty" and "contains ':'" | `127.0.0.1:abc` passed as an address; `\n` in any field flowed into the unit file and JSON | `validate()`: parse listen/api as `SocketAddr`, fixed-shape list fields (64-hex keys), absolute log_path, charset whitelist for version fields, explicit numeric bounds, and reject control chars in EVERY string field; test that a config with `\n` in each field fails to save |
| `'unsafe-inline'` crept into `script-src` | WRY then executes any injected inline script | Keep `script-src 'self'`; inline scripts move to files — verify zero `<script>` without `src=` in index.html before removing it; `style-src`/`style-src-attr 'unsafe-inline'` is acceptable only for `style=""` attributes, never for scripts |
| "Pushed" reported from the push message alone | Local commit existed but the remote ref disagreed | After push: `git ls-remote origin <branch> | cut -f1` must equal `git rev-parse HEAD`; report both hashes |
| Blocking sync calls (spawn/stop/systemctl, recursive dir copy) made directly inside an async command | They run on the runtime thread and stall every other command for seconds | Wrap them in `tokio::task::spawn_blocking(...)` at async call sites |
| Restart/stop via `pkill -f <pattern>` while a systemd unit is installed | The pattern can match unrelated cmdlines and fights the unit's `Restart=on-failure` | Unit installed → `systemctl --user restart/stop`; no unit → kill the RECORDED pid (`MainPID` from `systemctl --user show -p MainPID --value`, or the child id); pkill only as last-resort fallback |
| `last_<task>` kept only in guardian memory | Monitor restart wipes it → the duty fires immediately on every boot | Persist to a 0600 JSON in the data dir (atomic tmp+rename), load at state construction, save after each stamp |
| Test suite calls real `systemctl`/`pkill`/the real data dir | A routine `cargo test` stops or restarts the production node | Process control behind `ProcessBackend`; tests use `SpawnBackend` + tempdir + free port + crate-wide env lock + fail-fast guard on the real API port; real-binary tests `#[ignore]`d (`references/process-backend-isolation.md`) |
| reqwest error string embeds the request URL, and the bot URL embeds the token | Any network failure leaks the bot token into logs/UI | `e.without_url()` in every `map_err` on bot calls + sentinel-token leak test against a closed port |
| Secrets/config file created with `File::create`, chmod applied after | World-readable window between create and chmod | `OpenOptionsExt::mode(0o600)` at creation; on load warn if `mode & 0o077 != 0` |
| Tracked deploy templates / UI placeholders embed `/home/<build-user>/...` | Repo becomes machine-specific; paths rot on any other host | System units: `%h`; `.desktop` Exec: PATH-resolved binary names; HTML placeholders: `~`; gate: `git grep -n <user>` over tracked code must be empty |
| Daemon silently falls back to the default address when `listen`/`api` fails to parse | Monitor then watches the wrong port and the failure is invisible | On parse fallback `eprintln!` a warn naming the KEY (never the value) |

---

## Verification Checklist

Run in order before claiming the supervisor works:

1. **API responds directly**: `cargo run --bin test-api-client` — all 5 JSON-RPC methods return valid JSON
2. **Daemon binds promptly**: start the daemon on a scratch store, then `ss -tln` — the API port must be `LISTEN` within seconds, not after a slow bootstrap completes
3. **Fix proven on a scratch store**: run the newly built daemon against a throwaway store path and assert the real sockets open — this verifies the fix without needing the production unit restarted
4. **Default desktop tests are isolated; real-binary tests are `#[ignore]`d**: plain `cargo test` runs against `SpawnBackend` (tempdir, free port, own child only) and never touches the host's systemd unit, processes, or `~/.nexxus`. Tests that need the real daemon binary are marked `#[ignore]` and run in a DEDICATED step after `cargo build --release --bin nexxusd`: `cargo test --bins -- --ignored`. *Why:* an un-ignored start-flow test once ran real `systemctl --user stop` + `pkill` during a routine test run and STOPPED the production node.
5. **Desktop builds**: `cargo tauri build` — deb, rpm, appimage all succeed
5. **Desktop validates**: `desktop-file-validate ~/.local/share/applications/*.desktop` — no errors
6. **Icon resolves**: `gtk-update-icon-cache` runs without warnings
7. **Guardian starts daemon**: Click «Запустить ноду» — state transitions Stopped → Starting → Running
8. **Health monitoring works**: Toggle monitoring — failed_checks stays 0 when daemon is healthy
9. **Auto-restart works**: Kill nexxusd process — guardian detects unhealthy, restarts, state returns to Running
10. **Telegram notifications**: Set `NEXXUS_TG_BOT_TOKEN` and `NEXXUS_TG_CHAT_ID`, click «Тест Telegram» — message arrives
11. **systemd service**: `systemctl --user status nexxus-monitor` — active, enabled
12. **Supervisor survives its window**: close the dashboard window under systemd — the unit must stay active (not exit 0) and the tray icon must remain
13. **Tray**: icon visible with correct shape/colors, left click opens the dashboard, every menu action fires, «Full shutdown» stops the daemon, exits the monitor, and systemd does NOT restart it
14. **Rust gate green before every push**: `cargo test --bins` all pass AND `cargo clippy --bins -- -D warnings` clean — run at each stage, not only at the end
15. **Remote verified live after push**: `git ls-remote origin <branch> | cut -f1` == `git rev-parse HEAD` — a successful push message is not proof the ref moved

---

## Files Created This Pattern

| File | Purpose |
|------|---------|
| `nexxus-desktop/src-tauri/guardian.rs` | Guardian state machine, daemon start/restart/stop, health monitoring |
| `nexxus-desktop/src-tauri/telegram.rs` | Telegram Bot API client, notification methods |
| `nexxus-desktop/src-tauri/main.rs` | Tauri commands, AppState with Guardian, tray icon + menu, setup spawning auto-daemon-start + single health loop via `tauri::async_runtime::spawn` |
| `nexxus-desktop/src-tauri/api_client.rs` | WebSocket JSON-RPC client — requires `futures-util`, `tokio-tungstenite`, `url` Cargo deps |
| `nexxus-desktop/src/main.js` | Guardian UI functions, stage log, Telegram test |
| `nexxus-desktop/src/index.html` | Guardian panel markup, control buttons, stage log table |
| `nexxus-desktop/src/style.css` | Guardian panel styles, badge colors, log font |
| `nexxus-desktop/tauri.conf.json` | CSP connect-src, category Utility, frontendDist path |
| `nexxus-desktop/make_icons.py` | Icon generator (heptagon + letter, all sizes incl. tray) with pixel self-check — writes BOTH `src-tauri/icons/` and the bundle `icons/` set (PNG + `icon.svg`); rerun after any visual change and re-install the theme files |
| `deploy/desktop/nexxus-desktop-launch` | Launch script: monitor first, daemon second |
| `deploy/desktop/NeXXus-Node-Monitor.desktop` | Desktop shortcut pointing to current binary |
| `deploy/systemd/nexxus-monitor.service` | User systemd unit for unattended operation |