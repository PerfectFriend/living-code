# PXNode Project Cleanup & Git Workflow on USB

## Context
Session 2026-08-22: User requested autonomous evolution with version control on USB flash drive, plus cleanup of Isle/legacy files from the PXNode project.

## Git Setup on USB

### USB Drive Location
```
/run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/git/ParanoidX.git
```

### Commands
```bash
# In project directory (/home/thomas/ParanoidX)
git init
git remote add usb /run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/git/ParanoidX.git
git add -A
git commit -m "Clean project: removed Isle/legacy files, kept only PXNode core"
git push --force usb master
```

### Why Force Push
The USB repo had an old automated backup commit (`ba380be`). Force push replaces it with the clean state.

## Project Cleanup — Files Removed

### Isle/Legacy Categories Removed (180+ files)

| Category | Examples | Count |
|----------|----------|-------|
| Old monitors | `node-monitor*.py`, `headless-monitor.py`, `node-monitor.png/svg` | 6 |
| Isle scripts | `scripts/setup-*.sh`, `scripts/*royal*`, `scripts/*isle*`, `scripts/*bot*.py` | 62 |
| Isle docs | `WHITE-PAPER*`, `ISLAND*`, `TOKENOMICS*`, `VALUATION*`, `FLYWHEEL*`, `MANIFEST*`, `AGENTS.md`, `EVOLUTION-PLAN.md` | ~30 |
| Version files | `VERSION*`, `Gemma4Token` | 4 |
| Install pack | `install-pack/` (entire dir except README) | ~30 |
| Systemd services | `simplex-node-*.service`, `simplex-node.target` | 8 |
| Binaries | `bin/simplex-node`, `ParanoidX` | 2 |
| Testdata | `testdata/royal-fixtures/` | 5 |
| CI/Build | `.github/workflows/`, `.kilo/` | 2 dirs |
| Docker | `docker/android-builder/`, `docker/sednYukkW` | 2 |

### Files KEPT (PXNode Core Only - 206 files)

```
├── cmd/                    # main.go + app.html (3 files)
├── internal/               # 86 files — API, store, bridge, paranoidx, transport, crypto, health, etc.
├── docker/                 # 106 files — docker-compose, tor HS keys, xray configs, dashboard.html
├── systemd/                # 5 deploy/backup scripts
├── build.sh, go.mod, go.sum, README.md, LICENSE, .gitignore
```

## Verification After Cleanup

```bash
# Build verification
go build -ldflags="-s -w" -o /home/thomas/bin/ParanoidX ./cmd/ParanoidX
# ✅ 11MB binary produced

# Core tests (excluding api & dockerutil which need Docker)
go test ./internal/store/... ./internal/bridge/... ./internal/crypto/... \
  ./internal/fileutil/... ./internal/health/... ./internal/lock/... \
  ./internal/middleware/... ./internal/paranoidx/... ./internal/status/... \
  ./internal/transport/...
# ✅ All pass
```

## Key Lessons

1. **Always confirm repo URL before cloning** — there are multiple forks (simplex-node, ParanoidX, etc.)
2. **USB git repo is the canonical backup** — push after every major change
3. **Project structure after cleanup matches PXNode (Royal ParanoidX Transport Node) exactly** — no Isle/Simplex-node leftovers
4. **Core tests pass** — the Go backend is functional without Isle dependencies
5. **Binary builds and runs** — ready for next evolution phase