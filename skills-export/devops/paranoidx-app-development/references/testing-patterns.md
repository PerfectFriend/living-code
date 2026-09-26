# Testing Patterns for ParanoidX Apps

## Integration Tests (ServeHTTP for httptest)

```go
// Add ServeHTTP method for httptest integration testing
func (a *PX<Name>App) ServeHTTP(w http.ResponseWriter, r *http.Request) {
    a.mu.RLock()
    handler := a.server.Handler
    a.mu.RUnlock()
    if handler != nil {
        handler.ServeHTTP(w, r)
    }
}

func TestPX<Name>App_HTTPAPI(t *testing.T) {
    // Setup with store for persistence tests
    tempDir := t.TempDir()
    storeDB, err := store.Open(filepath.Join(tempDir, "test.db"))
    require.NoError(t, err)
    defer storeDB.Close()
    
    app, err := NewPX<Name>App(tempDir, storeDB)
    require.NoError(t, err)
    
    require.NoError(t, app.Start())
    defer app.Stop()
    
    // Test GET /status
    req := httptest.NewRequest(http.MethodGet, "/api/<name>/status", nil)
    w := httptest.NewRecorder()
    app.ServeHTTP(w, req)
    
    assert.Equal(t, http.StatusOK, w.Code)
    var status map[string]any
    json.Unmarshal(w.Body.Bytes(), &status)
    assert.True(t, status["running"].(bool))
}
```

## App-Specific Test Coverage Checklist

Each app should have tests for:

| Test Category | Examples |
|---------------|----------|
| **Lifecycle** | Start/Stop, IsRunning, concurrent Start/Stop |
| **Config** | GetConfig, UpdateConfig, persistence across restarts |
| **API Endpoints** | Each HTTP route returns correct status/JSON |
| **Web UI** | Root path serves HTML, static assets load |
| **Concurrency** | Multiple goroutines calling GetStatus/GetConfig |
| **Persistence** | Data survives Stop/Start cycle |
| **Resource Cleanup** | No goroutine leaks, no port binding issues |

**PX Radio specific tests** (13 tests): stations API, schedule API, playlist API, AI generate, stream server, Web UI, concurrent access, persistence, default config, scheduler config

**PX Roulette specific tests** (9 tests): match/status API, tags API, groups API, Web UI, concurrent access, premium config

## Test Constructor Patterns

**Standard App (AppStore-integrated):**
```go
inst := &appstore.AppInstallation{
    ID:        "test",
    ConfigDir: filepath.Join(tempDir, "config"),
    DataDir:   filepath.Join(tempDir, "data"),
    Config: map[string]any{"port": "0"},
}
app := NewPX<Name>App(inst, nil)
```

**Standalone App (direct store dependency):**
```go
storeDB, _ := store.Open(filepath.Join(tempDir, "test.db"))
app, _ := NewPX<Name>App(tempDir, storeDB)
```

## Running Tests

```bash
# Single app
go test ./internal/apps/px-radio/... -v

# All internal tests
go test ./internal/... -v

# With race detector
go test -race ./internal/apps/px-radio/...
```