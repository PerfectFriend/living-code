# Tauri 2.x API Migration Notes

## Window Access

Tauri 2.x does not expose `App::get_window()`. Use `app.get_webview_window("label")` instead. This applies in `setup()` closures and `SystemTrayEvent` handlers.

## Async Runtime in `setup()`

The `setup()` closure runs before the Tokio reactor is initialized. `tokio::spawn` panics with "there is no reactor running, must be called from the context of a Tokio 1.x runtime".

Workaround:

```rust
std::thread::spawn(move || {
    let rt = tokio::runtime::Runtime::new().unwrap();
    rt.block_on(async move {
        // async work here
    });
});
```

## System Tray

Tray configuration goes in `tauri.conf.json`:

```json
"tray": {
  "iconPath": "icons/icon-32.png",
  "title": "App Name",
  "menuOnLeftClick": false,
  "tooltip": "App tooltip"
}
```

`on_system_tray_event()` builder method does not exist in this Tauri 2.x version. Tray menu item clicks are not individually handleable via Rust builder API — use `visible: false` on the window and let the tray toggle visibility via `LeftClick` if supported, or expose all controls via Tauri commands invoked from the frontend.

## Enum `Default` Derive

```rust
#[derive(Default)]
enum State {
    #[default]
    Stopped,
    Starting,
    Running,
}
```

One variant must be marked `#[default]` or E0665 compile error occurs.

## Cargo Dependencies for WebSocket Client

Add explicitly to `Cargo.toml`:

```toml
futures-util = "0.3"
tokio-tungstenite = "0.21"
url = "2.5"
```

These are not transitive dependencies of `tauri` — missing them causes `E0432 unresolved import` errors.

## `tauri.conf.json` Schema

Unknown properties cause build failure:
- `bundle.macOS.*` — rejected
- `bundle.deb` — rejected
- `description`, `author` at top level — rejected
- `tray` at top level — rejected (goes inside `tray.` section)

Keep only: `identifier`, `productName`, `version`, `build`, `app`, `bundle` with `icon`, `category`, `shortDescription`.