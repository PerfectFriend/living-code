---
name: paranoidx-app-development
description: "Build ParanoidX apps: lifecycle, AppStore, UI, cleanup."
version: 1.0.0
author: Hermes Agent
platforms: [linux]
metadata:
  hermes:
    tags: [paranoidx, app-development, appstore, go, embedded-ui, testing]
    category: devops
---

# ParanoidX App Development Patterns

Класс-скилл для разработки приложений в экосистеме ParanoidX. Охватывает весь цикл: от создания структуры до интеграции в AppStore, тестирования и деплоя.

## Архитектура приложения

Каждое приложение следует единому паттерну:

```
internal/apps/px-<name>/
├── px_<name>.go         # Main app struct + lifecycle methods
├── config.json          # Runtime config (managed by AppStore)
├── static/              # Embedded web UI (HTML/JS/CSS)
│   ├── index.html
│   ├── app.js
│   └── style.css
├── data/                # Persistent data (SQLite, JSON, files)
└── tests/               # Unit + integration tests
```

### Обязательный интерфейс (AppInterface)

```go
type AppInterface interface {
    // Lifecycle
    Start(ctx context.Context) error
    Stop() error
    IsRunning() bool
    GetStatus() map[string]any
    
    // Config
    GetConfig() map[string]any
    UpdateConfig(cfg map[string]any) error
    
    // HTTP API (mounted at /api/apps/<name>/)
    RegisterRoutes(mux *http.Mux)
    
    // Cleanup
    Cleanup() error
}
```

### Базовая структура приложения

```go
// PX<Name>App implements the <Name> application
// Provides <description> via <protocol/tech>
// Integrates with: <dependencies>
type PX<Name>App struct {
    mu           sync.RWMutex
    installation *appstore.AppInstallation  // From AppStore
    config       map[string]any
    server       *http.Server
    dataDir      string
    // ... app-specific fields
}

// NewPX<Name>App creates a new instance
func NewPX<Name>App(installation *appstore.AppInstallation, deps ...) *PX<Name>App {
    return &PX<Name>App{
        installation: installation,
        config:       installation.Config,
        dataDir:      filepath.Join(installation.ConfigDir, "data"),
    }
}

// Start initializes and starts the app
func (a *PX<Name>App) Start(ctx context.Context) error {
    a.mu.Lock()
    defer a.mu.Unlock()
    
    if a.server != nil {
        return fmt.Errorf("already running")
    }
    
    // 1. Ensure data directories
    os.MkdirAll(a.dataDir, 0755)
    
    // 2. Load persisted state
    a.loadState()
    
    // 3. Setup HTTP routes
    mux := http.NewServeMux()
    a.RegisterRoutes(mux)
    
    // 4. Start HTTP server
    a.server = &http.Server{
        Addr:         ":" + a.config["port"].(string),
        Handler:      mux,
        ReadTimeout:  30 * time.Second,
        WriteTimeout: 30 * time.Second,
        IdleTimeout:  120 * time.Second,
    }
    
    go func() {
        if err := a.server.ListenAndServe(); err != http.ErrServerClosed {
            log.Printf("[px-<name>] server error: %v", err)
        }
    }()
    
    // 5. Start background workers
    a.startWorkers(ctx)
    
    return nil
}

// Stop gracefully shuts down the app
func (a *PX<Name>App) Stop() error {
    a.mu.Lock()
    defer a.mu.Unlock()
    
    var errs []error
    
    // 1. Stop HTTP server
    if a.server != nil {
        ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
        defer cancel()
        if err := a.server.Shutdown(ctx); err != nil {
            errs = append(errs, fmt.Errorf("server shutdown: %w", err))
        }
        a.server = nil
    }
    
    // 2. Stop background workers
    a.stopWorkers()
    
    // 3. Persist state
    a.saveState()
    
    // 4. Close any open resources (DB, files, connections)
    a.closeResources()
    
    return errors.Join(errs...)
}

// IsRunning returns true if app is started
func (a *PX<Name>App) IsRunning() bool {
    a.mu.RLock()
    defer a.mu.RUnlock()
    return a.server != nil
}

// GetStatus returns current status for dashboard
func (a *PX<Name>App) GetStatus() map[string]any {
    a.mu.RLock()
    defer a.mu.RUnlock()
    return map[string]any{
        "running":   a.server != nil,
        "config":    a.config,
        "data_dir":  a.dataDir,
        // ... app-specific status
    }
}

// GetConfig returns current config
func (a *PX<Name>App) GetConfig() map[string]any {
    a.mu.RLock()
    defer a.mu.RUnlock()
    cfg := make(map[string]any, len(a.config))
    for k, v := range a.config {
        cfg[k] = v
    }
    return cfg
}

// UpdateConfig updates config at runtime
func (a *PX<Name>App) UpdateConfig(cfg map[string]any) error {
    a.mu.Lock()
    defer a.mu.Unlock()
    
    // Validate config
    if err := a.validateConfig(cfg); err != nil {
        return err
    }
    
    // Apply changes
    for k, v := range cfg {
        a.config[k] = v
    }
    
    // Persist to AppStore
    a.installation.Config = a.config
    return a.installation.Save()
}

// Cleanup releases all resources (called on uninstall)
func (a *PX<Name>App) Cleanup() error {
    a.Stop()
    // Remove data directory if needed
    // os.RemoveAll(a.dataDir)
    return nil
}
```

## Embedded Web UI Pattern

### HTML Structure (static/index.html)

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PX <Name></title>
    <style>
        /* CSS variables from theme */
        :root {
            --bg: var(--background, #0a0a0f);
            --fg: var(--foreground, #e8e8ed);
            --muted: var(--muted-foreground, #7a7a8a);
            --accent: var(--accent, #00d4aa);
            --border: var(--border, #2a2a3a);
            --card: var(--card, #12121a);
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: system-ui, sans-serif; background: var(--bg); color: var(--fg); line-height: 1.6; }
        .container { max-width: 1200px; margin: 0 auto; padding: 1rem; }
        .card { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 1rem; margin-bottom: 1rem; }
        .btn { background: var(--accent); color: var(--bg); border: none; padding: 0.5rem 1rem; border-radius: 4px; cursor: pointer; }
        .btn:hover { opacity: 0.9; }
        .btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .input { background: var(--bg); border: 1px solid var(--border); color: var(--fg); padding: 0.5rem; border-radius: 4px; width: 100%; }
        .empty-state { color: var(--muted); text-align: center; padding: 2rem; }
        .status-indicator { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 0.5rem; }
        .status-running { background: #00d4aa; }
        .status-stopped { background: #ff4444; }
    </style>
</head>
<body>
    <div class="container">
        <header style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
            <h1>PX <Name></h1>
            <span id="statusBadge" class="status-indicator status-stopped"></span>
        </header>
        
        <main id="app">
            <!-- App-specific content -->
        </main>
    </div>
    
    <script type="module" src="/static/app.js"></script>
</body>
</html>
```

### JS Module (static/app.js)

```javascript
// PX <Name> Frontend
class PX<Name>App {
    constructor() {
        this.apiBase = '/api/apps/<name>';
        this.ws = null;
        this.init();
    }
    
    async init() {
        await this.loadStatus();
        this.bindEvents();
        this.connectWS();
    }
    
    async api(path, options = {}) {
        const res = await fetch(this.apiBase + path, {
            headers: { 'Content-Type': 'application/json' },
            ...options
        });
        if (!res.ok) throw new Error(await res.text());
        return res.json();
    }
    
    async loadStatus() {
        try {
            const status = await this.api('/status');
            this.updateStatusUI(status);
        } catch (e) {
            console.error('Failed to load status:', e);
        }
    }
    
    updateStatusUI(status) {
        const badge = document.getElementById('statusBadge');
        if (status.running) {
            badge.className = 'status-indicator status-running';
        } else {
            badge.className = 'status-indicator status-stopped';
        }
    }
    
    bindEvents() {
        // Bind UI events
    }
    
    connectWS() {
        // WebSocket for real-time updates
        this.ws = new WebSocket(`ws://${location.host}/api/apps/<name>/ws`);
        this.ws.onmessage = (e) => this.handleWSMessage(JSON.parse(e.data));
    }
    
    handleWSMessage(msg) {
        // Handle real-time updates
    }
}

document.addEventListener('DOMContentLoaded', () => new PX<Name>App());
```

### Go: Serving Static Files

```go
func (a *PX<Name>App) RegisterRoutes(mux *http.ServeMux) {
    // API routes
    mux.HandleFunc("/api/apps/<name>/status", a.handleStatus)
    mux.HandleFunc("/api/apps/<name>/config", a.handleConfig)
    // ... more API routes
    
    // WebSocket
    mux.HandleFunc("/api/apps/<name>/ws", a.handleWS)
    
    // Static files (embedded via //go:embed)
    // mux.Handle("/static/", http.StripPrefix("/static/", http.FileServer(http.FS(staticFiles))))
    
    // SPA fallback
    mux.HandleFunc("/app/", a.handleSPA)
    mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
        http.Redirect(w, r, "/app/", http.StatusFound)
    })
}
```

## Resource Cleanup Checklist

**Обязательно при Stop()/Cleanup():**

- [ ] `http.Server.Shutdown(ctx)` с таймаутом
- [ ] Отмена всех `context.Context` для воркеров
- [ ] Закрытие `sql.DB` / `badger.DB` / `bolt.DB`
- [ ] Закрытие всех `net.Listener`, `net.Conn`
- [ ] Остановка `time.Ticker` / `time.Timer`
- [ ] Флаш буферов логов / метрик
- [ ] Сохранение состояния (JSON/SQLite)
- [ ] Удаление временных файлов
- [ ] Отписка от pub/sub, event bus

**Паттерн для воркеров:**

```go
func (a *PX<Name>App) startWorkers(ctx context.Context) {
    a.workerCtx, a.workerCancel = context.WithCancel(ctx)
    
    // Worker 1: periodic task
    go func() {
        ticker := time.NewTicker(5 * time.Minute)
        defer ticker.Stop()
        for {
            select {
            case <-a.workerCtx.Done():
                return
            case <-ticker.C:
                a.doPeriodicTask()
            }
        }
    }()
    
    // Worker 2: message processing
    go func() {
        for {
            select {
            case <-a.workerCtx.Done():
                return
            case msg := <-a.msgChan:
                a.processMsg(msg)
            }
        }
    }()
}

func (a *PX<Name>App) stopWorkers() {
    if a.workerCancel != nil {
        a.workerCancel()
    }
    // Wait for workers to finish (with timeout)
    time.Sleep(500 * time.Millisecond)
}
```

## AppStore Integration

### Manifest (appstore.AppManifest)

```go
manifest := &appstore.AppManifest{
    ID:          "px-<name>",
    Name:        "PX <Name>",
    Version:     "1.0.0",
    Description: "<Description>",
    Author:      "ParanoidX Team",
    Category:    "communication", // or security, storage, network, media, tools
    Icon:        "icon.svg",
    MinVersion:  "0.1.0",
    Permissions: []string{
        "network",      // Outbound connections
        "storage",      // Persistent storage
        "crypto",       // Crypto operations
        "bridge",       // SimpleX bridge access
    },
    ConfigSchema: map[string]any{
        "port":         map[string]any{"type": "string", "default": "8080"},
        "auto_start":   map[string]any{"type": "bool", "default": true},
        "log_level":    map[string]any{"type": "string", "enum": ["debug", "info", "warn", "error"]},
    },
    EntryPoint:  "internal/apps/px-<name>/px_<name>.go",
    Assets:      []string{"static/*"},
}
```

### Installation Flow

1. User clicks "Install" in AppStore dashboard
2. AppStore copies app binary/assets to `~/.local/share/ParanoidX/apps/px-<name>/`
3. Creates `AppInstallation` with config dir, data dir, manifest
4. Calls `NewPX<Name>App(installation, deps...)`
5. Calls `app.Start(ctx)` 
6. Registers routes on main mux at `/api/apps/px-<name>/`
7. Adds to dashboard navigation

## Testing Patterns

### Unit Tests (internal/apps/px-<name>/px_<name>_test.go)

```go
func TestPX<Name>App_Lifecycle(t *testing.T) {
    // Setup
    tempDir := t.TempDir()
    inst := &appstore.AppInstallation{
        ID:        "test",
        ConfigDir: filepath.Join(tempDir, "config"),
        DataDir:   filepath.Join(tempDir, "data"),
        Config: map[string]any{
            "port": "0", // random port
        },
    }
    os.MkdirAll(inst.ConfigDir, 0755)
    os.MkdirAll(inst.DataDir, 0755)
    
    app := NewPX<Name>App(inst, nil)
    
    // Test Start
    ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
    defer cancel()
    require.NoError(t, app.Start(ctx))
    defer app.Stop()
    
    assert.True(t, app.IsRunning())
    
    // Test Status
    status := app.GetStatus()
    assert.True(t, status["running"].(bool))
    
    // Test Config
    cfg := app.GetConfig()
    assert.Equal(t, "0", cfg["port"])
    
    // Test UpdateConfig
    require.NoError(t, app.UpdateConfig(map[string]any{"log_level": "debug"}))
    assert.Equal(t, "debug", app.GetConfig()["log_level"])
    
    // Test Stop
    require.NoError(t, app.Stop())
    assert.False(t, app.IsRunning())
}
```

### Integration Tests

```go
func TestPX<Name>App_HTTPAPI(t *testing.T) {
    // ... setup app and start ...
    
    // Test GET /status
    resp, err := http.Get("http://localhost:" + port + "/api/apps/<name>/status")
    require.NoError(t, err)
    defer resp.Body.Close()
    assert.Equal(t, http.StatusOK, resp.StatusCode)
    
    var status map[string]any
    json.NewDecoder(resp.Body).Decode(&status)
    assert.True(t, status["running"].(bool))
}
```

## Common Pitfalls

| Pitfall | Prevention |
|---------|------------|
| **SimulateTraffic placeholder** | Never use `simulateTraffic()` — always start real transports (Tor/SimpleX/TURN). Audit `checksum: ""` fields and fill SHA256. |
| **checksum: "" // TODO** | SHA256 computed via `io.MultiWriter` during upload; verify on download with `handleVerify`. Built-in apps get `checksum: ""` + launcher script. |
| **performInstall = sleep infinity** | Full pipeline: `download → SHA256 verify → extract tar.gz → chmod +x → .version`. Built-in apps (checksum="") get `createBuiltinLauncher()`. |
| **generateProceduralMusic returns filename** | Generates real WAV (44.1kHz, 16-bit stereo) with FM synthesis, ADSR envelopes, harmonics per style (ambient/synthwave/lofi/drone). |
| **NewPXChatApp(dir, storeDB) signature** | Fixed to `NewPXChatApp(installation *AppInstallation, bridgeMgr *BridgeManager)` with proper dependency injection. |
| **Placeholder tracks in radio** | Real directory scanning + audio file detection; no "📻 No tracks yet" fallback when files exist. |

## Deployment Checklist

- [ ] `go build ./internal/apps/px-<name>/...` — clean build
- [ ] `go vet ./internal/apps/px-<name>/...` — no vet warnings
- [ ] `go test ./internal/apps/px-<name>/...` — all tests pass
- [ ] Static assets embedded via `//go:embed`
- [ ] Manifest registered in AppStore
- [ ] Default config values sensible
- [ ] Resource cleanup verified (no leaks after 10 start/stop cycles)
- [ ] Health check endpoint returns 200 when running
- [ ] WebSocket reconnection works
- [ ] Config hot-reload works without restart

## Telegram Reporting (every 20 steps)

```go
func (a *PX<Name>App) reportStep(step int, msg string) {
    if step%20 == 0 {
        telegram.Send(telegram.Message{
            ChatID:     -1004431090317,
            ThreadID:   252,
            Text:       fmt.Sprintf("📱 PX %s — Step %d: %s", "<Name>", step, msg),
            ParseMode:  "Markdown",
        })
    }
}
```

## Flash Drive Git Push

```bash
cd /home/thomas/ParanoidX
git add -A
git commit -m "px-<name>: <description>"
git push usb master
```

## Related Skills

- `devops/px-node-operations` — PX Node stack operations
- `devops/pxnode-monitor` — node monitor, onion reachability tests, DNS-through-Tor
- `hermes-agent/hermes-llm-key-management` — LLM keys for AI features
- `mlops/radio_music_pipeline` — Radio/music generation patterns
- `mlops/master-fm-radio` — Full radio automation

## Docker-free policy (owner decision 2026-08-25)

ParanoidX-сервисы должны работать НАТИВНО, без докера. Миграция SMP/XFTP выполнена —
пошаговая процедура и статус: `references/native-migration-no-docker-2026-08.md`.
SuperGuard-инфраструктура (postgres/redis/mediamtx) в докере остаётся.

## Инвентаризация бэкапов

- `references/backup-projects-inventory.md` — карта ценности проектов на F2DB-14E5
- `references/backup-projects-scan-2026-08-25.md` — скан 2026-08-25: шортлист 5
  проектов на возработку (paranoidx-sdk, narde, remix_simplex_audit, matrixx_work,
  RadioArmageddonFM) + наблюдения по остальным
- `references/matrixx-p-sdk-migration-2026-08-25.md` — MatrixX (Зарики) выбран владельцем
  как гостевое приложение магазина; каноническая копия /home/thomas/XAudit/MatrixX;
  аудит (libsimplex=заглушка, WebRTC stub), план миграции на PX SDK + GuestEntrypoint.
  ОБНОВЛЕНО 25.08.26: голосовая связь — согласованное ИСКЛЮЧЕНИЕ из «ноль permissions»
  (RECORD_AUDIO сохраняем); сигналинг звонков через SMP-очереди PX SDK.
  ОБНОВЛЕНО 25.08.26 (вечер): + CAMERA (видео и QR-сканер), железный запрет системных IME —
  только клавиатура PX SDK; новые нарды из AI Studio заменят GameEngine/GameScreen.
- `references/store-container-poc-2026-08-26.md` — PoC магазина-контейнера
  (DexClassLoader/PathClassLoader, контракт GuestEntrypoint, грабли сборки хоста и
  гостя, dexdump-проверка контракта без устройства) + ссылка на конвейер
  PXStoreExchange v1.1 (RC-стадия, accept.sh).