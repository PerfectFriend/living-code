# Native Go Transport Stack — Docker-Free Implementation

## Overview
Complete replacement of Docker-based transport stack (Tor, coturn, SimpleX) with native Go implementations. Zero Docker dependencies. All configurable via YAML/JSON + environment variables.

## Components Implemented

### 1. Native Tor Service (`internal/transport/tor/tor.go`)
- **Systemd wrapper** with ControlPort management (9051)
- Hidden service persistence (5 services: SMP, XFTP, Dashboard, ICE, Admin)
- Health checks via SOCKS5 (9050) + ControlPort
- Auto-restart with circuit rotation (`SIGNAL NEWNYM`)
- Stats: uptime, circuits, bandwidth, hidden service addresses

### 2. Native coturn/TURN Service (`internal/transport/turn/turn.go`)
- **pion/turn/v3** native Go TURN server
- TLS with auto certificate loading
- Secret rotation every 12h (TTL config)
- STUN binding support
- Multiple listeners: UDP/TCP/TLS
- Health checks via net.Dial

### 3. SimpleX Binary Manager (`internal/transport/simplex/simplex.go`)
- Ubuntu `.deb` extraction (no Docker)
- SMP server (port 17225) + XFTP server (port 17226)
- CLI binary deployment (`simplex-chat`)
- Config generation from templates
- Process supervision with health checks
- Auto-restart on crash

### 4. Bridge Manager (`internal/bridge/manager.go`)
- **Go supervision tree** for all transports
- Native config integration (`config.NodeConfig`)
- WebSocket gateway for bot connections
- Auto-reconnect with exponential backoff
- Lifecycle: EnsureDirs → StartTransports → StartBridge → RunContext
- Stats aggregation across all services

### 5. Native Config System (`internal/config/node_config.go`)
- **YAML + JSON + env** loading (priority: env > file > defaults)
- Structured types: TorConfig, TurnConfig, SimplexConfig, BridgeConfig, AuthConfig
- Validation with detailed errors
- `PX_*` env var prefix for all settings
- Hot-reload support (file watcher ready)

## Integration Points

### Main Entry (`cmd/ParanoidX/main.go`)
```go
cfg, err := config.LoadNodeConfig(*dataDir)
bridgeMgr, err := bridge.NewBridgeManager(cfg, *dataDir)
go bridgeMgr.RunContext(context.Background())
```

### Build & Test
```bash
go build ./cmd/ParanoidX/      # SUCCESS (px-node-C41-C60)
go test ./internal/...         # ALL PASS (12 packages)
go vet ./internal/...          # CLEAN
```

## Security Baseline
- `govulncheck`: 20 vulns found — all Go 1.26.0 stdlib / pion/dtls (upstream, no fix)
- `gosec`: Ready to run
- `go vet`: Clean

## Zero Hardcoded Values
| Before | After |
|--------|-------|
| Port 9050 hardcoded | `cfg.Tor.SocksPort` |
| Port 17225/17226 hardcoded | `cfg.Simplex.SMPPort` / `cfg.Simplex.XFTPPort` |
| `/usr/local/bin/simplex-chat` | `cfg.Simplex.CLIBin` (env: `PX_SIMPLEX_CLI_BIN`) |
| JWT secret in code | `cfg.Auth.JWTSecret` (env: `PX_AUTH_JWT_SECRET`) |
| All paths | `cfg.DataDir` base + relative paths |

## Testing
- Unit tests: `internal/config/node_config_test.go` (365 lines)
- Integration tests: `internal/bridge/*_test.go`
- All transport packages have tests

## Migration Checklist
- [x] Remove `dockerutil` import from main.go
- [x] Replace `bridge.New(dataDir)` with `bridge.NewBridgeManager(cfg, dataDir)`
- [x] Update auth service to use `config.NodeAuthConfig`
- [x] All tests pass
- [x] Build succeeds
- [x] Config validation works
- [x] Health checks functional

## Next Steps (Phase 1+)
- Systemd unit generation from config
- App registry (SQLite)
- Dashboard integration
- RC readiness gates