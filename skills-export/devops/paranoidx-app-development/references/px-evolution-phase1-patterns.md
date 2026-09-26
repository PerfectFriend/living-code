# ParanoidX Evolution Phase 1: Patterns & Anti-Patterns (Cycles 1-20)

## Key Patterns Discovered

### 1. Real Process Manager for Built-in Apps
**Problem:** AppStore used `sleep infinity` launcher scripts that exited immediately
**Solution:** Created `internal/appstore/process_manager.go` with:
- Real `os/exec.Cmd` process tracking with PID
- Log redirection to `$LOG_DIR/app_name.log`
- Graceful shutdown with SIGTERM → 10s timeout → SIGKILL
- Process state persisted in AppInstallation

```go
type AppProcess struct {
    AppID     string
    Cmd       *exec.Cmd
    PID       int
    StartTime time.Time
    LogFile   *os.File
    StdoutPipe io.ReadCloser
    StderrPipe io.ReadCloser
}

func (pm *ProcessManager) Start(appID, binPath string, env []string) error {
    cmd := exec.Command(binPath)
    cmd.Env = env
    // Setup pipes for log capture
    // Start process, track PID
}

func (pm *ProcessManager) Stop(appID string) error {
    // SIGTERM → wait 10s → SIGKILL
    // Close log files, cleanup
}
```

### 2. Config-Driven Defaults (No Hardcoded localhost)
**Pattern:** All default values in config struct, not in constructor
```go
// BAD - hardcoded in constructor
if config.BridgeWSURL == "" {
    config.BridgeWSURL = "ws://localhost:5223/ws"  // NEVER DO THIS
}

// GOOD - defaults in config struct
func DefaultPXChatConfig(dataDir string) PXChatConfig {
    return PXChatConfig{
        WebPort: 8081,
        BridgeWSURL: "",  // Empty = user must configure
        DataDir: filepath.Join(dataDir, "px-chat"),
    }
}

// In constructor: only validate required fields, don't inject defaults
if config.WebPort == 0 {
    config.WebPort = 8081  // Required field fallback OK
}
// BridgeWSURL stays empty - loaded from config file or env
```

### 3. Real Key Generation (No Placeholders)
**Anti-pattern:** `"placeholder-key-id"` in CryptoCloud
**Fix:** Real ed25519 key generation in `internal/api/cryptocloud.go`
```go
func generateEd25519KeyPair() (string, error) {
    _, privKey, err := ed25519.GenerateKey(rand.Reader)
    if err != nil { return "", err }
    pubKey := privKey.Public().(ed25519.PublicKey)
    keyID := base64.StdEncoding.EncodeToString(pubKey[:16])  // 16 bytes = 128 bits
    return keyID, nil
}
```

### 4. Procedural Audio Generation (Not Silence)
**Anti-pattern:** `time.Sleep(duration)` for audio streaming
**Fix:** `generateProceduralTrack()` in `internal/radio/stream_server.go`
- Creates actual WAV data (44.1kHz, 16-bit stereo)
- FM synthesis with ADSR envelopes
- Style-specific parameters (ambient/synthwave/lofi/drone)

### 5. Test Patterns for App Lifecycle
**Standard test template** for all PX apps:
```go
func TestPX<Name>App_Lifecycle(t *testing.T) {
    tempDir := t.TempDir()
    inst := &appstore.AppInstallation{
        ID: "test",
        ConfigDir: filepath.Join(tempDir, "config"),
        DataDir: filepath.Join(tempDir, "data"),
        Config: map[string]any{"port": "0"},  // random port
    }
    os.MkdirAll(inst.ConfigDir, 0755)
    os.MkdirAll(inst.DataDir, 0755)
    
    app := NewPX<Name>App(inst, deps)
    
    // Start
    ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
    defer cancel()
    require.NoError(t, app.Start(ctx))
    defer app.Stop()
    
    assert.True(t, app.IsRunning())
    
    // Status
    status := app.GetStatus()
    assert.True(t, status["running"].(bool))
    
    // Config persistence
    require.NoError(t, app.UpdateConfig(map[string]any{"log_level": "debug"}))
    assert.Equal(t, "debug", app.GetConfig()["log_level"])
    
    // Stop
    require.NoError(t, app.Stop())
    assert.False(t, app.IsRunning())
}
```

### 6. Deadlock-Free Lock Order
**Issue:** `AcknowledgeAlert`/`ResolveAlert` called `updateAlert` which also locked mutex
**Fix:** Inline the update logic instead of calling `updateAlert`:
```go
func (a *PXGuardApp) AcknowledgeAlert(id string) error {
    a.mu.Lock()
    defer a.mu.Unlock()
    for i := range a.alerts {
        if a.alerts[i].ID == id {
            a.alerts[i].Acknowledged = true
            // Inline update (no nested lock)
            a.sortAlerts()
            alertFile := filepath.Join(a.config["data_dir"].(string), "alerts", a.alerts[i].ID+".json")
            data, _ := json.MarshalIndent(&a.alerts[i], "", "  ")
            return os.WriteFile(alertFile, data, 0600)
        }
    }
    return fmt.Errorf("alert not found: %s", id)
}
```

### 7. Stats Increment in Public Wrappers
**Issue:** `ProcessEvent` public wrapper didn't increment `EventsProcessed` like HTTP handler
**Fix:** Mirror the HTTP handler stats logic in public methods:
```go
func (a *PXGuardApp) ProcessEvent(source, eventType string, details map[string]any) []string {
    event := map[string]any{...}
    triggered := a.processEvent(event)
    
    // Increment stats like HTTP handler
    a.mu.Lock()
    a.stats.EventsProcessed++
    a.stats.LastUpdate = time.Now().Unix()
    a.mu.Unlock()
    
    return triggered
}
```

## Anti-Patterns to Avoid

| Anti-Pattern | Why It's Wrong | Correct Approach |
|-------------|----------------|------------------|
| `config.Field = "hardcoded_default"` in constructor | Can't configure via file/env; breaks deployments | Defaults in `DefaultConfig()` func, constructor only validates required fields |
| `placeholder-key-id` / `simulate*` functions | Production code with fake data | Real implementation even if simple; use crypto/rand, real APIs |
| `time.Sleep()` for streaming | Produces silence, no real data | Generate actual content (WAV, JSON, metrics) |
| Nested mutex locks in helpers | Deadlocks when called from locked context | Inline logic in public methods, or document lock hierarchy |
| Tests with exact counts for dynamic defaults | Flaky when default rules change | Test ranges or min/max; verify behavior not exact numbers |

## Verification Checklist (Run After Every Change)

```bash
# 1. Build
go build ./...

# 2. All app tests
go test ./internal/appstore/...
go test ./internal/apps/px-chat/...
go test ./internal/apps/px-guard/...
go test ./internal/apps/px-tunnel/...
go test ./internal/radio/...
go test ./internal/api/...

# 3. No hardcoded localhost in app code
grep -rn "127\.0\.0\.1\|localhost:" --include="*.go" internal/apps/ | grep -v "_test.go"

# 4. No placeholders
grep -rn "placeholder\|simulate\|TODO.*implement" --include="*.go" internal/ | grep -v "_test.go"
```

## Next Phase Readiness

Phase 2 (cycles 21-40) should start with:
1. **PX Tunnel**: Tor hidden service creation via control port (real `.onion` address)
2. **PX Radio**: Scheduler integration + ACE-Step pipeline
3. **PX Roulette**: WebRTC data channel via TURN
4. **PX Chat**: Full SimpleX invite→connect→message E2E
5. **PX Guard**: Graceful shutdown + signal handling (SIGTERM/SIGINT)