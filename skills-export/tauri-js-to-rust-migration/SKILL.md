---
name: tauri-js-to-rust-migration
description: Use when porting Tauri v2 JS frontend logic to Rust invoke.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags:
      - tauri
      - rust
      - migration
      - invoke
      - tts
      - espeak-ng
    related_skills:
      - tauri-desktop-app-development
---

# Tauri v2 JS→Rust Migration

## When to Use
Migrating business logic from JavaScript frontend to Rust `invoke` commands in a Tauri v2 desktop app — proxy config parsing, sing-box generation, TTS replacement, sidecar installer — while keeping HTML/CSS as an unchanged thin client.

**Core principle**: Keep HTML/CSS unchanged as thin client; move parsing, generation, business logic into Rust `invoke` commands in `lib.rs`.

## Workflow
1. Identify JS logic to migrate (bridge-config.js, sysops.js, Python TTS server)
2. Create shared Rust crate in workspace Cargo.toml members
3. Port JS logic to Rust pure functions (parse_link, parse_profiles, build_config, etc.)
4. Register commands in tauri::generate_handler![...] in lib.rs
5. Keep frontend as thin client over invoke (no HTML/CSS changes)
6. Write unit tests porting JS test fixtures
7. Verify workspace builds: cargo build, cargo build --release

## Command registration & async pitfalls (Tauri 2.x)
- **An async `#[tauri::command]` that takes `State<'_, T>` (or any reference) MUST return `Result<T, E>`** — the compiler rejects plain `T` with "async commands that contain references as inputs must return a Result". Fix: keep the logic in a plain `async fn inner(...)` and make the command a thin wrapper returning `Ok(inner(...).await)`.
- **`rusqlite::Connection` is not `Send`** — read/write the DB inside a sync block and drop the connection BEFORE the first `.await`, otherwise the future is not `Send` and `generate_handler!` fails to compile.
- **`MutexGuard` is not `Send` either** — clone the value out of the guard and drop the guard before any `.await`.
- **JS arg names are camelCased**: a Rust param `egress_strict` arrives in `invoke('cmd', { egressStrict: ... })`. Get it wrong and the arg is silently `undefined`.
- **Build in this toolchain**: `source ~/build/env.sh && cargo build --release`; `CARGO_TARGET_DIR` is redirected, so the binary lands at `~/build/cache/cargo-target/release/<name>`, NOT `target/release/<name>` — scripts and launchers must point there.
- **Frontend views come in two kinds**: (a) static `<section class="view" id="v-x">` in index.html + an entry in the JS `tabs` array (nav button is auto-created); (b) sections built dynamically by a JS module (pattern: `build()` with an early-return guard like `if (Q('#v-voice')) return;`) that also appends its own nav button. For kind (b) NEVER add the section to index.html — you get a duplicate nav entry and dead buttons; extend the JS template string instead. For kind (a) add both the section and the tabs entry.
- i18n dictionaries are keyed by the original Russian source string (exact or prefix match for interpolations); a MutationObserver translates dynamically added DOM, so new UI text needs no i18n wiring.

## TTS on Rust with espeak-ng
Replace Python XTTS-v2 (1.8 GB models) with axum + espeak-ng on 127.0.0.1:8420.
Endpoints: GET /health, GET /voices, POST /speak (WAV 22050 Hz), POST /stt (501).
Token: X-W420-Token from W420_TTS_TOKEN env.

## Rust installer
tools/w420-installer CLI: --with-tts, --without-sidecars, --grant-tun.
Downloads sing-box sidecar, creates ~/.w420/tts.json + tts.env with token.

## MEDIA reports
hermes --profile cathedral send --to telegram:<chat_id>:<topic_id> "MEDIA:/path.md"

## Pitfalls
- Window-level OS operations (set_fullscreen, set_decorations, minimize, set_size) belong in a Rust `#[tauri::command]` called via `invoke(...)`, not in JS via `window.__TAURI__.window.getCurrentWindow()` — the JS path compiles but behaves unreliably in the built binary; the command should return the new state (e.g. `{fullscreen: bool}`) so JS can sync its UI flags.
- regex-lazy doesn't exist on crates.io → use regex with inline Regex::new
- once_cell::Lazy poisons on test failure → compile Regex inline, avoid Lazy
- W420Error with Serialize/Deserialize → std::io::Error doesn't implement those traits, remove derives
- serde_json::Map → BTreeMap<String, Vec<String>> for typed config fields
- WireGuard section case-insensitive → section.to_lowercase() + as_deref()
- WireGuard current_peer → Option<&mut> with peers.last_mut(), not &peers[0]
- SS base64 userinfo → base64_decode_urlsafe; srv/sp via rfind(':'); pass.as_str()
- build_config empty profile list → return error
- espeak-ng library vs binary → apt-get install -y espeak-ng for binary
- grant-tun non-fatal → warn and continue, TUN needs manual sudo setcap
- cargo build --release doesn't embed frontend → use cargo tauri build for bundles
- pgrep -x misses full-path daemon → pgrep -f "<daemon>.*<arg>"

## Verification
1. cargo test -p w420-core --test config_gen — all pass
2. cargo build — exit 0
3. cargo build — release — exit 0
4. TTS /health → ready, espeak-ng
5. TTS /speak Russian text → WAV 22050 Hz 16-bit mono
6. Installer --with-tts → ~/.w420/ created, sing-box installed
7. Each stage report via hermes MEDIA returns "sent"
