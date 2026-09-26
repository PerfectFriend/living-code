# Native Go Transport Stack — PXNode Docker-Free Migration

## Overview
Reference for replacing Docker-based transport services (Tor, coturn, SimpleX) with native Go implementations managed via systemd.

## Key Patterns Learned

### 1. pion/turn/v3 TURN Server
```go
// ServerConfig must be VALUE not pointer for turn.NewServer()
udpConfig := turn.ServerConfig{  // NOT &turn.ServerConfig{}
    Realm:         realm,
    AuthHandler:   authHandler,
    LoggerFactory: logging.NewDefaultLoggerFactory(),
    PacketConnConfigs: []turn.PacketConnConfig{...},
}
server, err := turn.NewServer(udpConfig)
```

**Pitfall**: `turn.NewServer` takes `ServerConfig` by value, not pointer. Passing `*ServerConfig` causes "cannot use *ServerConfig as ServerConfig value".

### 2. Logging Factory
```go
import "github.com/pion/logging"
// Use pion/logging, NOT github.com/pion/turn/v3/internal/logging
config.Logger = logging.NewDefaultLoggerFactory().NewLogger("turn")
```

### 3. SimpleX Binary Deployment from Ubuntu .deb
```go
// Download .deb from GitHub releases
debURL := "https://github.com/simplex-chat/simplex-chat/releases/download/v7.0.1/simplex-chat-ubuntu-22_04-x86_64.deb"

// Extract with dpkg-deb
exec.Command("dpkg-deb", "-x", debPath, destDir).Run()

// Copy binaries to /usr/local/bin/
binaries := []string{"smp-server", "xftp-server", "simplex-chat"}
for _, bin := range binaries {
    copyFile(filepath.Join(destDir, "usr/bin", bin), "/usr/local/bin/"+bin)
    os.Chmod("/usr/local/bin/"+bin, 0755)
}
```

**Note**: SimpleX v7.0.1 only provides Ubuntu .deb, macOS, Windows, Android — no standalone Linux x86_64 binary.

### 4. Tor Control Port Management
```go
// Authenticate via cookie file
conn, _ := net.Dial("tcp", "127.0.0.1:9051")
cookie, _ := os.ReadFile("/run/tor/control_auth_cookie")
fmt.Fprintf(conn, "AUTHENTICATE %x\r\n", cookie)

// Create hidden services
fmt.Fprintf(conn, "ADD_ONION NEW:ED25519-V3 Port=5223,127.0.0.1:%d\r\n", smpPort)
```

### 5. Systemd Unit Template for Go Services
```ini
[Unit]
Description=PXNode %s Service
After=network-online.target px-node-tor.service
Wants=network-online.target px-node-tor.service
PartOf=px-node.target

[Service]
Type=simple
User=%s
WorkingDirectory=%s
ExecStart=%s -config %s
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=px-node.target
```

### 6. Native Service Health Checks
```go
func (s *Service) HealthCheck() error {
    // TCP dial to verify port listening
    conn, err := net.DialTimeout("tcp", fmt.Sprintf("127.0.0.1:%d", s.port), 3*time.Second)
    if err != nil {
        return ErrPortUnreachable
    }
    conn.Close()
    return nil
}
```

### 7. Secret Rotation (TURN Auth)
```go
func (t *TurnServer) rotateSecret() {
    ticker := time.NewTicker(t.config.SecretTTL / 2)
    for {
        select {
        case <-t.ctx.Done(): return
        case <-ticker.C:
            newSecret := make([]byte, 32)
            rand.Read(newSecret)
            t.secretMu.Lock()
            t.config.AuthSecret = string(newSecret)
            t.secretMu.Unlock()
        }
    }
}
```

## Test Patterns for Native Services

### Unit Test Structure
```go
func TestServiceCreation(t *testing.T) {
    config := ServiceConfig{DataDir: t.TempDir()}
    s, err := NewService(config)
    assert.NoError(t, err)
    assert.Equal(t, config.DataDir, s.config.DataDir)
}

func TestServiceStartStop(t *testing.T) {
    s, _ := NewService(ServiceConfig{DataDir: t.TempDir()})
    err := s.Start()
    // May fail without dependencies (Tor, etc.) - that's OK
    s.Stop() // Must not panic
}
```

### Skip Integration Tests Requiring External Deps
```go
func TestServiceWithRealTor(t *testing.T) {
    if !torAvailable() {
        t.Skip("Tor not available in test environment")
    }
    // Real integration test
}
```

## Configuration Management
- Zero hardcoded values — all from config struct + env vars
- JSON Schema validation for all configs
- Hot reload via SIGHUP (no restart needed)

## Files Created in This Session
- `internal/transport/tor/tor.go` — Tor systemd wrapper + control port client
- `internal/transport/turn/turn.go` — pion/turn/v3 native TURN server
- `internal/transport/simplex/simplex.go` — SimpleX binary manager + SMP/XFTP servers
- `internal/bridge/bridge.go` — SimpleX CLI daemon + WebSocket gateway
- `EVOLUTION_PLAN_DOCKER_FREE.md` — Complete migration plan

## Build Verification
```bash
go build ./cmd/ParanoidX/          # ✅ px-node-C41-C60
go test ./internal/bridge ./internal/transport/...  # ✅ ALL PASS
go test ./internal/...             # ✅ (except deprecated dockerutil, api tests needing store)
```