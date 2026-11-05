---
name: tauri-backend-module-development
description: Add feature modules to a Tauri v2 Rust backend workspace.
version: 1.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - tauri
      - backend
      - rust
      - module
      - invoke
      - workspace
    related_skills:
      - tauri-desktop-app-development
      - rust-cargo-development
---

# Tauri Backend Module Development

**Core Principle**: Each feature module is self-contained: types, manager struct, SQLite DB, and Tauri invoke commands. Register it in three places in `lib.rs` (mod declaration, `.manage()`, `invoke_handler`). All code comments in Russian. Reports after each phase in Russian via MEDIA to topic 252.

---

## When to Use
Adding a new feature module (e.g. hosts admin, threat monitor, security AI, daemon supervisor) to an existing Tauri v2 Rust backend that uses a cargo workspace with `app/src-tauri` as the binary crate.

---

## Tauri 2.x Specifics

- **Window access**: `app.get_window("label")` does not exist in Tauri 2.x. Use `app.get_webview_window("label")`.
- **System tray icon**: configure via `tauri.conf.json` `tray.iconPath` (relative path from config dir). Do NOT use `SystemTrayMenu` or `.system_tray()` in Rust code — these methods do not exist in Tauri 2.x stable.
- **Headless start**: set `windows[].visible: false` in `tauri.conf.json` so the app starts minimized to tray without showing a window.
- **Daemon auto-start on app launch**: in `setup()`, spawn `std::thread::spawn` with a local `tokio::runtime::Runtime` — `tokio::spawn` panics inside `setup()` because no Tokio reactor is running yet.
- **Environment variables for credentials**: never hardcode tokens/API keys in source or `tauri.conf.json`. Read via `std::env::var("...").ok()` and set via shell or `systemctl --user set-environment`.

---

## Mandatory Workflow

### Step 1: Add dependencies to `app/src-tauri/Cargo.toml`

Add any new crate dependencies before writing code. Common ones:

```toml
rusqlite = { version = "0.36", features = ["bundled"] }
chrono = "0.4"
uuid = { version = "1", features = ["v4"] }
```

Then run `cargo check -p w420` to confirm the dependency resolves.

### Step 2: Create the module file in `app/src-tauri/src/`

File structure (all comments in Russian):

1. **Module doc comment** — `//!` describing purpose
2. **Types** — `#[derive(Debug, Clone, Serialize, Deserialize)]` structs for data, results, config
3. **Manager struct** — holds `Mutex<Vec<...>>`, `Mutex<HashMap<...>>`, `PathBuf` to SQLite DB
4. **Manager impl** — `new()`, `init_db()`, CRUD methods, business logic
5. **`impl Default`** — calls `Self::new().expect(...)`
6. **Tauri commands** — `#[tauri::command]` pub functions taking `state: tauri::State<'_, Manager>`
7. **`#[cfg(test)] mod tests`** — at least 2 unit tests per module

Key patterns:
- SQLite DB path: `~/.w420/<module>.db`, created via `std::env::var("HOME")` + `std::fs::create_dir_all`
- Manager state held in `Mutex` for interior mutability
- `impl Default` required for `.manage()` registration

### Step 3: Register in `app/src-tauri/src/lib.rs`

Three registration points, in order:

1. **Module declaration**: `mod module_name;` — add to the module list
2. **State management**: `.manage(module_name::Manager::default())` — add to the `.manage()` chain on the Tauri builder
3. **Invoke handler**: `module_name::command_name` — add to `tauri::generate_handler![...]`

All three must be present for the command to be callable from the frontend.

### Step 4: Build and test

```bash
source ~/build/env.sh
cd /home/thomas/w420-install
cargo check -p w420
cargo test -p w420 module_name
cargo build --release
```

`cargo build --release` compiles the entire workspace including the Tauri binary.

---

## Pitfalls Encountered (Never Repeat)

| Pitfall | Root Cause | Prevention |
|---------|------------|------------|
| `crate::w420_ai::` unresolved import | `w420-ai` is a workspace dependency, not a submodule of the app crate. `crate::` only resolves intra-crate paths. | Use `w420_ai::` (external crate path), not `crate::w420_ai::` |
| `MutexGuard` borrowed after `drop()` | `MutexGuard<'_, T>` does not implement `Copy`; `drop()` consumes it. Cloning fields before `drop()` avoids the borrow-after-move error. | Clone needed fields (`let x = config.field.clone(); drop(config);`) before using them after the lock scope ends |
| Value moved into struct, then borrowed | Moving `findings` into `ThreatScanResult` consumes it; later `for finding in &findings` borrows a moved value. | Use `findings.clone()` when constructing the struct if `findings` is needed afterward |
| Missing `pub fn` on method | Writing `pub list_auto_responses(&self)` instead of `pub fn list_auto_responses(&self)` — Rust parses it as a field/associated item, not a method. | Always write `pub fn` for methods in `impl` blocks |
| `#[derive(Clone)]` on struct with `Option<Child>` | `std::process::Child` does not implement `Clone`, so derived `Clone` fails on `HostSession`. | Remove `Clone` from structs containing non-Clone fields like `Option<Child>` |
| `Connection::close()` returns `Result<Connection, Connection>` | The `close()` method consumes and returns the connection; mapping the error requires `map_err(|_| ())` or similar to discard the connection value. | Use `.map_err(|_| "...")?` or handle the returned `Connection` explicitly |
| `status.as_u16()` returns `u16`, not `String` | Assigning `u16` to a `String` field (e.g. `AIError::Http.status`) fails type checking. | Call `.to_string()`: `status.as_u16().to_string()` |
| `error!()` macro returns `()` | `error!()` is a logging macro that returns unit, not an error value. Using it as a return expression yields `()`. | Replace `error!(...)` with `return Err(AIError::Database(...))` or similar explicit error return |
| `#[derive(Default)]` on enum with no `#[default]` variant | Rust requires exactly one variant annotated `#[default]` when deriving `Default` on an enum. | Add `#[default]` to one variant, or implement `Default` manually |
| `tokio::spawn` in `setup()` closure | No Tokio reactor is running inside `setup()`; `tokio::spawn` panics with "there is no reactor running". | Use `std::thread::spawn` with a local `tokio::runtime::Runtime::new().block_on(...)` |
| `app.get_window("label")` not found | Method renamed in Tauri 2.x. | Use `app.get_webview_window("label")` |
| Hardcoded credentials in source | Tokens committed to git are a security violation and will be rejected. | Read via `std::env::var().ok()`, set via environment or systemd user service |
| async `#[tauri::command]` with `State<'_, T>` returning a plain value | Tauri requires async commands with reference inputs to return `Result` (E0277) and the generated future to be `'static`/`Send` (E0597: `__tauri_message__` borrowed). | Thin wrapper: `async fn cmd(...) -> Result<T, String> { Ok(inner(...).await) }` with a plain non-command inner fn holding the logic |
| `rusqlite::Connection` or `MutexGuard` alive across `.await` | Neither is `Send`, so the command future stops being `Send` and the crate fails to compile. | Do all DB/lock work in a sync block and drop the guard/connection BEFORE the first `.await` |
| JS `invoke()` argument name mismatch | Tauri converts snake_case Rust params to camelCase in JS: `timeout_ms`→`timeoutMs`, `os_type`→`osType`, `voice_id`→`voiceId`, `auto_on_alert`→`autoOnAlert`. | Call invoke with camelCase keys; a runtime "missing required argument" means the casing is wrong, not the arg |
| Manager method called from another module's command | Methods are private by default (`fn start_ids`), invisible outside their module. | Mark cross-module-called manager methods `pub` |
| Duplicate view section added to index.html | A JS module that self-builds its view (guard like `if (Q('#v-voice')) return`) silently skips ALL wiring when the section id already exists in the HTML — buttons stay dead. | Extend the JS module's innerHTML template and its wiring block; never add a same-id section to index.html |

---

## Verification Checklist

- [ ] `cargo check -p <app_crate_name>` — exit 0
- [ ] `cargo test -p <app_crate_name> <module_name>` — all module tests pass
- [ ] `cargo build --release` — entire workspace compiles
- [ ] Module registered in all three places in entry point
- [ ] All `#[command]` functions are `pub`
- [ ] State has `impl Default` or explicit `new()` constructor
- [ ] `get_webview_window()` used, not `get_window()`
- [ ] Tray icon configured in `tauri.conf.json` `tray.iconPath`, not via Rust API
- [ ] No hardcoded credentials in source or config files
- [ ] Code comments in Russian

---

## References

- `references/tauri2-api-notes.md` — Tauri 2.x API differences and migration notes

---

## Reporting (User Preference)

After each phase of work:
1. Write a markdown report to `/home/thomas/.hermes/cache/scratch/fase<N>-report.md`
2. Send via: `hermes --profile cathedral send --to telegram:-1004431090317:252 "MEDIA:<path>"`
3. Reports in Russian
4. Do not stop between phases until the finale

---

## Finale Deliverables

When the feature set is complete:
1. Full audit of all code
2. Debug session for any remaining issues
3. Technical documentation (`TECHNICAL_DOCS.md`)
4. System administrator guide (`SYSADMIN_GUIDE.md`)
5. Final report (`FINAL_REPORT.md`)
