# Tauri 2.x API Notes

## Window access

Tauri 2.x renamed `app.get_window("label")` to `app.get_webview_window("label")`. The old method does not exist and will fail compilation.

## System tray

Tauri 2.x does NOT expose `SystemTrayMenu`, `TrayMenuBuilder`, or `.system_tray()` methods on the `Builder` in stable. The tray icon is configured declaratively in `tauri.conf.json`:

```json
{
  "tray": {
    "iconPath": "icons/icon-32.png",
    "title": "App Name",
    "menuOnLeftClick": false
  }
}
```

Tray click handling and context menus are not available via Rust API in Tauri 2.x stable.

## Headless / tray-only start

Set `visible: false` on the window config so the app starts without showing a window:

```json
{
  "app": {
    "windows": [
      {
        "label": "main",
        "visible": false
      }
    ]
  }
}
```

The window can be shown later via `window.show()` from a tray click handler or Tauri command.

## Daemon auto-start in setup()

`tokio::spawn` panics inside `setup()` because no Tokio reactor is running yet. Use `std::thread::spawn` with a local runtime:

```rust
std::thread::spawn(move || {
    let rt = tokio::runtime::Runtime::new().unwrap();
    rt.block_on(async move {
        // async work here
    });
});
```

## Credentials

Never hardcode API tokens or keys in source or `tauri.conf.json`. Read from environment:

```rust
std::env::var("NEXXUS_TG_BOT_TOKEN").ok()
```

Set via shell export or `systemctl --user set-environment KEY=VALUE` before starting the app.

---

## Build command

Use `cargo tauri build` (not `cargo build --release`) for Tauri apps — the former processes `tauri.conf.json` and embeds web assets into the binary.