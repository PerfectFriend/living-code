# Tauri v2 app structure audit checkpoints

## Rust backend layer
- Cargo.toml: dependencies, tauri version, sidecar declarations, build features
- tauri.conf.json: allowlist, security policy, external protocols, capabilities
- src-tauri/src/lib.rs: plugin registration, command handlers, state management
- src-tauri/src/main.rs: app entry, window setup, menu
- src-tauri/src/bridge.rs, sysops.rs, tor.rs, updates.rs, harden.rs: domain modules — read each for real vs simulated behavior
- src-tauri/binaries/: sidecar binaries (sing-box, trivy, gitleaks) — verify they exist and match sidecars.lock.json SHA-256

## Frontend layer
- app/dist/index.html: the shipped UI; script tags reveal which modules load
- app/dist/*.js: bridge, voice, ai-provider, sysops, bridge-config — check for Tauri __TAURI__ invocation guards
- app/src/: may be empty or absent; do not assume source lives here

## Config layer
- config/w420.config.json: app-specific runtime configuration
- config/rust-toolchain.toml: pinned toolchain channel
- app/.gitignore: what is excluded from builds

## Tooling layer
- tools/fetch-sidecars.mjs + sidecars.lock.json: sidecar download with integrity verification
- tools/tests/*: integration tests against real binaries (sing-box, OpenVPN, WireGuard)
- tts-server/: local TTS server (FastAPI, XTTS-v2) — check auth, bind address, consent flag

## Verification sources
- install.log: actual build and install outcomes (npm install, tauri build, sidecar downloads, test runs)
- tests/fixtures/: expected inputs/outputs for bridge config tests
- CARGO_TARGET_DIR vs src-tauri/target/: confirm launch scripts point at the real binary location
