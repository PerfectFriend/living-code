---
name: tauri-desktop-monitor-app
description: Use when building Tauri desktop apps for local Rust daemons.
version: "1.0.0"
author: "Hermes Agent"
license: "MIT"
metadata:
  hermes:
    tags: ["tauri", "desktop", "websocket", "json-rpc", "rust-daemon", "dashboard"]
    related_skills: []
---

# Tauri Desktop Monitor App for Rust Daemon

Build a Tauri 2.x desktop application that monitors a local Rust daemon via WebSocket JSON-RPC API, with dashboard panels, background window management, and optional system tray.

## When to use
- User wants a desktop GUI for a Rust daemon (P2P node, indexer, storage service) running locally
- The daemon exposes a local WebSocket or HTTP API on localhost
- The frontend needs to poll daemon status, peers, storage, and send commands back

## Procedure

### 1. Scaffold the Tauri project
Create the crate next to the daemon crate (e.g. `nexxus-desktop/` alongside `crates/nexxus-node/`):

```toml
# Cargo.toml
[package]
name = "nexxus-desktop"
version = "0.1.0"
edition = "2021"

[workspace]

[dependencies]
tauri = { version = "2", features = ["tray-icon"] }
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["full"] }
tokio-tungstenite = "0.21"
tungstenite = "0.21"
url = "2"
futures-util = "0.3"

[build-dependencies]
tauri-build = { version = "2", features = [] }

[[bin]]
name = "nexxus-desktop"
path = "src-tauri/main.rs"
```

```rust
// build.rs — REQUIRED in crate root, not src-tauri/
fn main() {
    tauri_build::build();
}
```

### 2. Configure tauri.conf.json (Tauri 2.x field names)
- `devPath` → `devUrl`
- `distDir` → `frontendDist`
- `externalBinary` → `externalBin`
- `icon` must be an array: `["src-tauri/icons/icon.png"]`
- `systemTray` is NOT a top-level field in Tauri 2.x — configure tray in code via `SystemTrayBuilder`
- `security.csp` goes inside `app.security`, not top-level

### 3. Write src-tauri/main.rs
- Define `AppState` with `Arc<Mutex<ApiClient>>`
- Export Tauri commands that proxy JSON-RPC requests to the local API
- In `setup`, hide window on `CloseRequested` instead of exiting (keeps app in background)
- Use `get_webview_window()` + `use tauri::Manager;` (not `get_window()`)

```rust
use tauri::{Manager, command};
use std::sync::Arc;
use tokio::sync::Mutex;

struct AppState { api_client: Arc<Mutex<NexxusApiClient>> }

#[command]
async fn node_status(state: tauri::State<'_, AppState>) -> Result<serde_json::Value, String> {
    let client = state.api_client.lock().await;
    client.request("node_status", serde_json::json!({})).await.map_err(|e| e.to_string())
}

fn main() {
    let api_client = Arc::new(Mutex::new(NexxusApiClient::new("ws://127.0.0.1:4010")));
    tauri::Builder::default()
        .manage(AppState { api_client })
        .setup(|app| {
            let window = app.get_webview_window("main").unwrap();
            let window_clone = window.clone();
            window.on_window_event(move |event| {
                if let tauri::WindowEvent::CloseRequested { .. } = event {
                    let _ = window_clone.hide();
                }
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![node_status, ...])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
```

### 4. Write the WebSocket API client (src-tauri/api_client.rs)
- Use `tokio_tungstenite::connect_async` + `futures_util::{SinkExt, StreamExt}`
- Open a new WebSocket connection per request (simple MVP model)
- Send JSON-RPC 2.0 request, wait for response with 5s timeout

```rust
use futures_util::{SinkExt, StreamExt};
use tokio_tungstenite::connect_async;
use tungstenite::Message;
use url::Url;

let (ws_stream, _) = connect_async(url).await?;
let (mut sender, mut receiver) = ws_stream.split();
sender.send(Message::Text(request.to_string())).await?;
let msg = tokio::time::timeout(Duration::from_secs(5), receiver.next()).await??;
```

### 5. Frontend (vanilla JS + Vite)
- `index.html` with dashboard metric cards and data tables
- `main.js` calls `window.__TAURI__.invoke('command_name', {...})`
- `style.css` with dark theme
- Auto-refresh every 5s via `setInterval`

### 6. Build and verify
```bash
cargo build --release
# Binary lands in ~/build/cache/cargo-target/release/nexxus-desktop
```

## Pitfalls

- **`Arc::get_mut()` fails when Arc is already cloned** — if `P2pNetwork` is wrapped in `Arc` and cloned for the API client before calling `with_local_api()`, `get_mut()` returns `None` and panics. Fix: make `local_api` a field `Arc<Mutex<Option<Arc<LocalApi>>>>` and set it via `async fn set_local_api()` after both `Arc`s exist.
- **Tauri 2.x config field names changed**: `devPath` → `devUrl`, `distDir` → `frontendDist`, `externalBinary` → `externalBin`. Using old names fails `tauri::generate_context!()` with "unknown field".
- **`icon` must be an array** in `tauri.conf.json`, not a bare string.
- **`get_window()` does not exist on `&mut App`** in Tauri 2.x — use `get_webview_window()` and import `tauri::Manager`.
- **`SystemTrayBuilder` is not in `tauri` root** in v2 — tray API differs from v1; if tray is needed, add `tauri-plugin-tray` or use the v2 tray builder pattern.
- **`futures_util::SinkExt` and `StreamExt` must both be in scope** for `WebSocketStream.split()` + `.send()`. Importing only `StreamExt` leaves `.send()` unresolved.
- **`tokio-tungstenite` 0.21 without `tokio-runtime` feature** — specifying `features = ["tokio-runtime"]` causes build errors; use bare `tokio-tungstenite = "0.21"`.
- **Build output path**: Tauri binary lands in `~/build/cache/cargo-target/release/`, not in the project's `target/`, when using the shared build cache at `~/build`.
- **No display / headless host**: If `DISPLAY` is empty and `Xvfb` is not installed, Tauri GUI windows will not show. Debug the API directly instead: add a `[[bin]] test-api-client` in `Cargo.toml`, copy `src-tauri/api_client.rs` body into the test file (convert `//!` doc comments to `//` regular comments), and run `cargo run --bin test-api-client` to verify all JSON-RPC methods against `ws://127.0.0.1:4010`.
- **pgrep -x misses full-path processes**: `pgrep -x nexxusd` will not find a daemon launched by its full binary path. Use `pgrep -f "nexxusd.*store.redb"` to detect an already-running instance before trying to start a second one (which would fail on the redb lock).

## Verification
- `cargo clippy --workspace --all-targets -- -D warnings` — clean
- `cargo test --workspace` — all tests pass
- `cargo build --release` — binary produced
- `cargo run --bin test-api-client` — verify all JSON-RPC methods against the running daemon (works without a display)
- Run daemon, then desktop app; confirm WebSocket connection to `ws://127.0.0.1:4010` succeeds and dashboard populates
