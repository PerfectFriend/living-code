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
// Pseudocode pattern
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

**Pitfall**: Don't skip the readiness wait — the daemon binds ports gradually; probing immediately returns `Connection refused` even though the process exists.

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
User=thomas
Environment="WAYLAND_DISPLAY=wayland-0"
ExecStart=/path/to/nexxus-desktop
# Token never in the unit: TelegramBot::new() reads env first, falls back to a 0600 secrets file
Restart=on-failure
RestartSec=5

[Install]
WantedBy=graphical-session.target
```

**Token & restart policy**: never embed `NEXXUS_TG_BOT_TOKEN` in the unit or any tracked config — `TelegramBot::new()` reads the env var first, then falls back to a 0600 secrets file (e.g. `$HOME/.hermes/secrets/<bot>_token`), trimming whitespace and never logging the value; use `Restart=on-failure`, because a guardian has a deliberate full-shutdown tray action (`exit(0)`) that `Restart=always` would resurrect.

**Install:**
```bash
cp deploy/systemd/nexxus-monitor.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now nexxus-monitor.service
```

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

## References

- `references/tauri-2x-api-migration.md` — detailed Tauri 2.x API differences from 1.x: window access, async runtime in setup, tray configuration, enum Default derive, WebSocket cargo deps, config schema constraints.

---

## Pitfalls Encountered (Never Repeat)

| Pitfall | Root Cause | Prevention |
|---------|------------|------------|
| `TelegramBot` not `Clone` | `Arc::new(bot.clone())` requires `Clone` on the inner type | Add `#[derive(Clone)]` to `TelegramBot` |
| `.map_err` on unfutured future | Calling `.map_err()` before `.await` | Always `.await.map_err(...)` |
| Missing `#[command]` on Tauri command | `generate_handler!` can't find the function | Add `#[command]` to every async command |
| CSP blocks WebSocket to local API | `security.csp` lacks `connect-src` for `ws://127.0.0.1:4010` | Add `connect-src 'self' ws://127.0.0.1:4010` to `tauri.conf.json` |
| `pgrep -x` misses full-path process | Process name differs from binary name | Use `pgrep -f "pattern.*args"` |
| Daemon not ready when API probed | Ports bind asynchronously | Poll API with retry loop (up to 30s) |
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
| Missing WebSocket cargo deps | `futures-util`, `tokio-tungstenite`, `url` not declared | Add all three explicitly to `Cargo.toml` |
| Sidecar service path assumptions | `/opt/...` needs a sudo password the agent cannot type; system python is PEP-668/uv-managed | Put sidecars under a user-writable dir (`~/.w420/<svc>/` with its own `.venv`), config in `~/.w420/<svc>.json` (`dir`/`python`/`port`), token in `~/.w420/<svc>.env`; spawn with `Command::new(python).arg("-m").arg(module).current_dir(dir)` + env token, then poll `GET /health` until ready before marking Running |

---

## Verification Checklist

Run in order before claiming the supervisor works:

1. **API responds directly**: `cargo run --bin test-api-client` — all 5 JSON-RPC methods return valid JSON
2. **Desktop builds**: `cargo tauri build` — deb, rpm, appimage all succeed
3. **Desktop validates**: `desktop-file-validate ~/.local/share/applications/*.desktop` — no errors
4. **Icon resolves**: `gtk-update-icon-cache` runs without warnings
5. **Guardian starts daemon**: Click «Запустить ноду» — state transitions Stopped → Starting → Running
6. **Health monitoring works**: Toggle monitoring — failed_checks stays 0 when daemon is healthy
7. **Auto-restart works**: Kill nexxusd process — guardian detects unhealthy, restarts, state returns to Running
8. **Telegram notifications**: Set `NEXXUS_TG_BOT_TOKEN` and `NEXXUS_TG_CHAT_ID`, click «Тест Telegram» — message arrives
9. **systemd service**: `systemctl --user status nexxus-monitor` — active, enabled
10. **Tray**: icon visible with correct shape/colors, left click opens the dashboard, every menu action fires, «Full shutdown» stops the daemon, exits the monitor, and systemd does NOT restart it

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