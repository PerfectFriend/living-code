---
name: hermes-desktop-installation
description: "Install, build, and troubleshoot Hermes Desktop (Electron app) on Linux/macOS/Windows. Covers the --include-desktop flag, Electron build process, chrome-sandbox permissions, and common failure modes."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [hermes, desktop, electron, installation, troubleshooting]
    related_skills: [hermes-agent]
---

# Hermes Desktop Installation

Hermes Desktop is a **native Electron application** separate from the CLI. It is **NOT built by default** when you run the standard installer (`curl ... | bash`).

## Critical: The `--include-desktop` Flag

```bash
# Default CLI-only install (NO desktop app)
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash

# Full install WITH desktop app
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --include-desktop
```

The flag triggers the `desktop` bootstrap stage which:
1. Runs `npm ci` at repo root (installs Electron ~150MB + workspace deps)
2. Runs `npm run pack` in `apps/desktop` (tsc + vite + electron-builder --dir)
3. Produces unpacked app at `apps/desktop/release/linux-unpacked/Hermes` (Linux)
4. Configures `chrome-sandbox` with root:root 4755 (requires sudo)

## Manual Build (if source already present)

```bash
cd ~/.hermes/hermes-agent
export PATH="$HOME/.hermes/node/bin:$PATH"  # Node 26+ from Hermes-managed install
npm ci
cd apps/desktop
CSC_IDENTITY_AUTO_DISCOVERY=false npm run pack
# Linux: configure sandbox (requires sudo)
sudo chown root:root ../release/linux-unpacked/chrome-sandbox
sudo chmod 4755 ../release/linux-unpacked/chrome-sandbox
```

## Common Failure Modes

| Symptom | Cause | Fix |
|---------|-------|-----|
| `hermes desktop` → "couldn't find a built desktop" | Desktop never built | Re-run install with `--include-desktop` |
| Electron download stalls/hangs | GitHub throttled/blocked | Set `ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/` and retry |
| `chrome-sandbox` permission denied | Sandbox not root:root 4755 | Run sudo chown/chmod commands above |
| Vite/tsc crashes on `npm run pack` | Node version too old (<26) | Use Hermes-managed Node: `export PATH="$HOME/.hermes/node/bin:$PATH"` |
| `npm ci` fails with EACCES/EEXIST | Root-owned ~/.npm from prior `sudo npm` | `sudo chown -R $USER:$USER ~/.npm` |

## Verification

```bash
# Check if desktop binary exists
ls -la ~/.hermes/hermes-agent/apps/desktop/release/linux-unpacked/Hermes

# Test launch
hermes desktop
# Or directly:
~/.hermes/hermes-agent/apps/desktop/release/linux-unpacked/Hermes
```

## Desktop Entry Files

Standard locations (created by installer or manually):
- `~/Desktop/hermes.desktop`
- `~/.local/share/applications/hermes.desktop`

Exec line should point to the built binary:
```
Exec=/home/thomas/.hermes/hermes-agent/apps/desktop/release/linux-unpacked/Hermes
```

## References

- `references/electron-build-troubleshooting.md` — Detailed error transcripts and mirror fallback procedure
- `references/linux-sandbox-setup.md` — chrome-sandbox permissions deep dive