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
Environment="NEXXUS_TG_BOT_TOKEN=<token>"
Environment="NEXXUS_TG_CHAT_ID=<chat>"
ExecStart=/path/to/nexxus-desktop
Restart=always
RestartSec=5

[Install]
WantedBy=graphical-session.target
```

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
Exec=sh -c 'if ! pgrep -f "nexxusd.*store.redb" > /dev/null; then /path/to/nexxusd /path/to/store.redb & sleep 2; fi; export WAYLAND_DISPLAY=...; /path/to/nexxus-desktop'
```

**Pitfall**: The `.desktop` Exec must point to the **current built binary**, not a stale copy in `~/.local/bin/`. Copy the new binary after every `cargo tauri build`.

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
| `.desktop` category invalid | `Network` rejected by Tauri bundler | Use `Utility` |
| Wayland display not set | `DISPLAY` empty on KDE/GNOME | `export WAYLAND_DISPLAY=wayland-0` or auto-detect |
| Window hidden by default | Tauri doesn't call `show()` automatically | `window.show()` + `window.set_focus()` in `setup()` |

---

## Verification Checklist

Run in order before claiming the supervisor works:

1. **API responds directly**: `cargo run --bin test-api-client` — all 5 JSON-RPC methods return valid JSON
2. **Desktop builds**: `cargo tauri build` — deb, rpm, appimage all succeed
3. **Guardian starts daemon**: Click «Запустить ноду» — state transitions Stopped → Starting → Running
4. **Health monitoring works**: Toggle monitoring — failed_checks stays 0 when daemon is healthy
5. **Auto-restart works**: Kill nexxusd process — guardian detects unhealthy, restarts, state returns to Running
6. **Telegram notifications**: Set `NEXXUS_TG_BOT_TOKEN` and `NEXXUS_TG_CHAT_ID`, click «Тест Telegram» — message arrives
7. **systemd service**: `systemctl --user status nexxus-monitor` — active, enabled

---

## Files Created This Pattern

| File | Purpose |
|------|---------|
| `nexxus-desktop/src-tauri/guardian.rs` | Guardian state machine, daemon start/restart/stop, health monitoring |
| `nexxus-desktop/src-tauri/telegram.rs` | Telegram Bot API client, notification methods |
| `nexxus-desktop/src-tauri/main.rs` | Tauri commands, AppState with Guardian, setup with health monitor spawn |
| `nexxus-desktop/src/main.js` | Guardian UI functions, stage log, Telegram test |
| `nexxus-desktop/src/index.html` | Guardian panel markup, control buttons, stage log table |
| `nexxus-desktop/src/style.css` | Guardian panel styles, badge colors, log font |
| `nexxus-desktop/tauri.conf.json` | CSP connect-src, category Utility, frontendDist path |
| `deploy/desktop/nexxus-desktop-launch` | Launch script: monitor first, daemon second |
| `deploy/desktop/NeXXus-Node-Monitor.desktop` | Desktop shortcut pointing to current binary |
| `deploy/systemd/nexxus-monitor.service` | User systemd unit for unattended operation |