#!/usr/bin/env bash
# Verify Tauri 2.x desktop app build and runtime readiness
set -e

APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$APP_DIR"

echo "=== 1. Frontend Build ==="
npm run build

echo "=== 2. Rust Build ==="
export PATH="$HOME/build/bin:$PATH"
cargo build --release

echo "=== 3. Binary Check ==="
ls -la "$HOME/build/cache/cargo-target/release/nexxus-desktop"

echo "=== 4. Port Check (requires nexxusd running) ==="
ss -tlnp | grep -E '4001|4010' || echo "WARNING: Ports 4001/4010 not open — start nexxusd first"

echo "=== 5. API Probe ==="
cargo run --bin test-api-client 2>&1 || echo "WARNING: API probe failed — nexxusd may not be running"

echo "=== DONE ==="
