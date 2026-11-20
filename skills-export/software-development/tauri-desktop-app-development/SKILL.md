---
name: tauri-desktop-app-development
description: Build and debug Tauri 2.x desktop apps with Rust backend.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - tauri
      - desktop
      - rust
      - websocket
      - json-rpc
    related_skills:
      - dashboard-fullstack-development
      - rust-cargo-development
---

## When to Use
Building, fixing, or debugging Tauri 2.x desktop applications with a Rust backend and web frontend that communicates with a local daemon (WebSocket JSON-RPC, IPC, or similar).

---

# Tauri 2.x Desktop App Development

**Core Principle**: **Докажи перед тем, как заявить. Каждый компонент проверяется изолированно: бэкенд API, фронтенд сборка, связь между ними. Без визуального подтверждения окна — не говорить «работает».**

---

## Mandatory Workflow

### 1. Backend API Verification (First)
Before touching the frontend, prove the local daemon API responds:

```bash
# Check ports are open
ss -tlnp | grep -E '4001|4010'

# Test WebSocket JSON-RPC directly
cargo run --bin test-api-client  # or equivalent probe
```

Every API method (node_status, node_peers, node_chunks, node_epoch, node_tor) must return valid JSON before the frontend is considered connected.

### 2. Tauri 2.x Frontend Configuration
These are the exact settings that must be correct:

**tauri.conf.json**:
- `frontendDist` → path to BUILT output (e.g. `"src-tauri/gen"`), NOT source dir
- `devUrl` → dev server URL (e.g. `"http://localhost:1420"`)
- `windows[].title`, `windows[].width`, `windows[].height`
- `security.csp` — harden it: `script-src` must NOT contain `'unsafe-inline'` (write no inline scripts; the Tauri build fails on CSP violations); `'unsafe-inline'` is acceptable only in `style-src-attr` for style attributes

**vite.config.js**:
- `root: 'src'` — directory containing `index.html`
- `build.outDir` → same as `frontendDist` in tauri.conf.json
- `build.emptyOutDir: true`

**src/index.html**:
- `<script type="module" src="main.js"></script>` — must be module, not plain script
- No inline CSP violations

**src/main.js**:
- `import { invoke } from '@tauri-apps/api/core'` — NOT `window.__TAURI__.invoke`
- All Tauri commands use `invoke('command_name', { args })`

**src-tauri/main.rs**:
- `window.show()` + `window.set_focus()` in `setup()` — window won't appear without it
- `tauri::generate_handler![...]` lists all commands
- `AppState` wrapped in `Arc<Mutex<...>>` for shared API client

### 3. Build Sequence (Order Matters)
Tauri 2.x apps must be built with `cargo tauri build`, not plain `cargo build --release`. The Tauri CLI processes `tauri.conf.json`, embeds the frontend, and wires the WebView bridge. `cargo build --release` compiles the Rust binary but skips Tauri's asset embedding — the binary will run but the WebView won't load the frontend.

**Prerequisite:** Install tauri-cli once:
```bash
cargo install tauri-cli --version ^2
```

```bash
# 1. Build frontend
cd nexxus-desktop && npm run build

# 2. Build with Tauri CLI (required — processes tauri.conf.json and embeds frontend)
export PATH="$HOME/build/bin:$PATH"
cargo tauri build

# 3. Verify binary exists
ls -la target/release/nexxus-desktop  # or build cache path
```

### 4. Runtime Launch on Wayland Host
Most Linux hosts (KDE, GNOME) run Wayland, not X11. `DISPLAY` will be empty.

```bash
export WAYLAND_DISPLAY=wayland-0  # or detect: ls /run/user/$(id -u)/wayland-*

# Launch from terminal to see Rust stderr
/home/thomas/build/cache/cargo-target/release/nexxus-desktop 2>&1 | tee /tmp/nex-desktop.log
```

**Never** rely on double-clicking or .desktop files for first-launch debugging — stderr is invisible.

---

## Pitfalls Encountered (Never Repeat)

| Pitfall | Root Cause | Prevention |
|---------|------------|------------|
| `frontendDist: "../src-tauri/gen"` resolves relative to project root, not config dir | Relative path in `tauri.conf.json` is resolved from the Cargo project root (where `Cargo.toml` lives), not from `tauri.conf.json`'s directory. `"../src-tauri/gen"` can escape the project entirely. | Always use `src-tauri/gen` (no `../`) so it resolves from project root to `nexxus-desktop/src-tauri/gen` |
| `vite.config.js root: '.'` instead of `'src'` | Vite can't find `index.html` | `root` must be the directory containing `index.html` |
| `<script src="main.js">` without `type="module"` | ESM imports (`@tauri-apps/api/core`) fail in classic script | Always use `<script type="module">` when importing Tauri API |
| `window.__TAURI__.invoke` without import | Tauri 2.x removed global `__TAURI__`; must import from package | `import { invoke } from '@tauri-apps/api/core'` |
| Window not visible after launch | Tauri windows are hidden by default until `show()` is called | Add `window.show()` + `window.set_focus()` in `setup()` |
| `DISPLAY` empty on Wayland host | X11 not available; only Wayland socket exists | Set `WAYLAND_DISPLAY=wayland-0`; detect via `ls /run/user/$(id -u)/wayland-*` |
| `pgrep -x nexxusd` misses daemon | Process launched via full path, name differs | Use `pgrep -f "nexxusd.*store.redb"` to match by args/path |
| F12 doesn't open dev tools in Tauri | Tauri doesn't bind F12 to dev tools by default | Run binary from terminal; check stderr/Rust logs |
| `Connection refused` to localhost:4010 | nexxusd not running, or frontend binary built without Tauri CLI (frontend not embedded) | Rebuild `cargo tauri build`; verify ports with `ss -tlnp` |
| `futures::executor::block_on()` inside sync Tauri `#[command]` | Tauri 2.x runs commands inside tokio runtime; `block_on` inside an already-running runtime panics with "cannot start a runtime from within a runtime" | Make the command `pub async fn`, use `.await` on async calls instead of `block_on` |
| `std::sync::MutexGuard` not `Send` across `.await` | `MutexGuard` from `std::sync::Mutex` does not implement `Send`; holding it across an `.await` point breaks `future: Send` required by Tauri command futures | Scope the lock in a block that ends before the first `.await`: `let val = { let g = mutex.lock()?; g.field.clone() };` |
| `rusqlite::Connection` not `Send` across `.await` | `rusqlite::Connection` (via `AIProviderDB`) is not `Send`; keeping it alive across `.await` breaks `future: Send` | Drop the DB connection in a block before any `.await`; copy needed data into owned `String`/`Vec` first |
| `KeyRotation::add_provider()` / `add_key()` called without `.await` | Both methods are `async` (they write to `Arc<RwLock<...>>`); calling without `.await` creates a Future that never runs — providers/keys never load into rotation | Always `.await` on `add_provider`, `add_key`, `chat_completion_with_rotation` |
| `generate_handler![]` missing new commands | New Tauri `#[command]` functions must be listed in `tauri::generate_handler![...]` or they are unreachable from the frontend | Add every new command to the `invoke_handler` macro call in `main.rs`/`lib.rs` |
| `.manage()` not called for new state struct | New state types registered via `.manage(Type::default())` must be added before `.invoke_handler()`; otherwise `State<'_, Type>` in command signatures fails | Add `.manage(NewType::default())` alongside existing `.manage()` calls in `run()` |
| `'unsafe-inline'` left in CSP `script-src` | The Tauri build rejects inline scripts when CSP forbids them; a leftover `'unsafe-inline'` either breaks the build or silently disables the XSS mitigation | Remove `'unsafe-inline'` from `script-src` in `tauri.conf.json`; move any needed inline script into a bundled module file |

---

## Debugging Checklist (Run in Order)

1. **Is nexxusd running?** `pgrep -f "nexxusd.*store.redb"` and `ss -tlnp | grep 4010`
2. **Does API respond?** Run test client against `ws://127.0.0.1:4010`
3. **Is frontend binary fresh?** Rebuild with `cargo tauri build` after any source change
4. **Are there Rust errors?** Launch from terminal, capture `stderr`
5. **Is window visible?** `window.show()` + `window.set_focus()` in setup
6. **Is Wayland display set?** `export WAYLAND_DISPLAY=wayland-0`

---

## Verification Script

Probe the WebSocket API before claiming the desktop app works:

```bash
# test-api-client: connects to ws://127.0.0.1:4010, calls node_status,
# node_peers, node_chunks, node_epoch, node_tor
# All must return valid JSON; any failure blocks frontend integration
```
