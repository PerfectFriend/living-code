# System Log Aggregator Pattern - PXNode/ParanoidX

## Overview
Centralized log aggregation system that collects, parses, and serves logs from multiple application sources and system logs through a single API endpoint with filtering capabilities.

## Architecture

### Log Sources
| Source | File Pattern | Description |
|--------|-------------|-------------|
| Main App | `paranoidx.log` | Primary ParanoidX server logs |
| Auth | `auth.log` | Authentication events (login, PIN, tokens) |
| Bridge | `bridge.log` | SimpleX bridge, transport layer |
| VPN | `vpn.log` | VPN1/VPN2 connection events |
| Tor | `tor.log` | Tor hidden service events |
| Docker | `docker.log` | Container health/status events |
| System | `/var/log/syslog`, `/var/log/messages`, `/var/log/auth.log` | System-level events (filtered) |

### Log Entry Structure
```go
type SystemLogEntry struct {
    Timestamp int64  `json:"timestamp"`  // Unix timestamp
    Level     string `json:"level"`      // error, warning, info, debug
    Source    string `json:"source"`     // paranoidx, auth, bridge, vpn, tor, docker, system
    Message   string `json:"message"`    // Parsed message content
    Raw       string `json:"raw"`        // Original log line
}
```

## Implementation Details

### Core Types (internal/api/log_aggregator.go)
```go
type LogAggregator struct {
    dataDir string  // Base directory for app logs
}

func NewLogAggregator(dataDir string) *LogAggregator
func (la *LogAggregator) GetLogs(limit int) []SystemLogEntry
func (la *LogAggregator) readLogFile(filename string) []SystemLogEntry
func (la *LogAggregator) readSystemLogs() []SystemLogEntry
func (la *LogAggregator) parseLogLine(line string) SystemLogEntry
```

### Timestamp Parsing
Supports two formats:
1. **ParanoidX format:** `2026/08/22 19:25:22 INFO [transport] hub initialized apps=5`
2. **RFC3339 format:** `2026-08-22T19:25:22Z message content`

### Level Detection
```go
func detectLevel(line string) string {
    lower := strings.ToLower(line)
    if strings.Contains(lower, "error") || strings.Contains(lower, "err ") || 
       strings.Contains(lower, "fatal") || strings.Contains(lower, "panic") {
        return "error"
    }
    if strings.Contains(lower, "warn") {
        return "warning"
    }
    if strings.Contains(lower, "debug") {
        return "debug"
    }
    return "info"
}
```

### Source Tagging
- App logs: source = filename without `.log` (paranoidx, auth, bridge, vpn, tor, docker)
- System logs: source = "system" (filtered for "paranoidx"/"paranoid")

### Sorting & Filtering
```go
// Sort by timestamp descending (newest first)
sort.Slice(allLogs, func(i, j int) bool {
    return allLogs[i].Timestamp > allLogs[j].Timestamp
})

// Apply filters
if sourceFilter != "" {
    logs = filter(logs, func(l SystemLogEntry) bool {
        return strings.EqualFold(l.Source, sourceFilter)
    })
}
if levelFilter != "" {
    logs = filter(logs, func(l SystemLogEntry) bool {
        return strings.EqualFold(l.Level, levelFilter)
    })
}
```

## API Endpoint

### GET /api/admin/system-logs
**Authentication:** Requires admin role (RequireAdmin middleware)

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| limit | int | 500 | Max entries to return (1-2000) |
| source | string | "" | Filter by source (paranoidx, auth, bridge, vpn, tor, docker, system) |
| level | string | "" | Filter by level (error, warning, info, debug) |

**Response:**
```json
{
  "logs": [
    {
      "timestamp": 1787420463,
      "level": "info",
      "source": "paranoidx",
      "message": "hub initialized apps=5"
    },
    {
      "timestamp": 1787420460,
      "level": "error",
      "source": "vpn",
      "message": "connection failed: timeout"
    }
  ],
  "count": 102
}
```

## Usage Examples

### Basic Request
```bash
curl -H "Authorization: Bearer <admin_token>" \
  http://localhost:8080/api/admin/system-logs
```

### Filter by Source
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8080/api/admin/system-logs?source=auth"
```

### Filter by Level
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8080/api/admin/system-logs?level=error"
```

### Combined Filters with Pagination
```bash
curl -H "Authorization: Bearer <admin_token>" \
  "http://localhost:8080/api/admin/system-logs?source=paranoidx&level=error&limit=50"
```

## Integration in main.go

```go
import "ParanoidX/internal/api"

// In createAuthHandler or main route setup:
mux.Handle("/api/admin/system-logs", authService.RequireAdmin(
    api.HandleSystemLogs(api.NewLogAggregator(dataDir))
))
```

## Dashboard Integration

### Admin JS (dashboard/assets/js/admin.js)
```javascript
async loadSystemLogs() {
    const params = new URLSearchParams();
    if (this.logSourceFilter) params.append('source', this.logSourceFilter);
    if (this.logLevelFilter) params.append('level', this.logLevelFilter);
    params.append('limit', this.logLimit || 500);
    
    const result = await this.apiRequest(`/admin/system-logs?${params}`);
    this.renderLogs(result.data.logs);
}
```

### UI Controls
- **Source dropdown:** All / paranoidx / auth / bridge / vpn / tor / docker / system
- **Level dropdown:** All / error / warning / info / debug
- **Limit input:** Number (default 500)
- **Auto-refresh:** Optional interval (e.g., 30s)

## Testing

### Unit Test (internal/api/log_aggregator_test.go)
```go
func TestLogAggregator(t *testing.T) {
    dir := t.TempDir()
    
    // Create test log files
    os.WriteFile(filepath.Join(dir, "paranoidx.log"), []byte(
        "2026/08/22 19:25:22 INFO [transport] hub initialized apps=5\n" +
        "2026/08/22 19:25:23 ERROR [vpn] connection failed\n"), 0644)
    
    la := NewLogAggregator(dir)
    logs := la.GetLogs(100)
    
    if len(logs) != 2 {
        t.Fatalf("expected 2 logs, got %d", len(logs))
    }
    if logs[0].Level != "error" || logs[1].Level != "info" {
        t.Fatalf("sorting failed: got %s then %s", logs[0].Level, logs[1].Level)
    }
}
```

### Integration Test
```bash
# 1. Start server
/home/thomas/bin/ParanoidX -listen 0.0.0.0:8080 &

# 2. Login as admin
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)

# 3. Test endpoint
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/api/admin/system-logs?limit=5"

# 4. Verify response structure
# Should have: {"logs":[...],"count":N}
```

## Performance Notes

- **Read-only** — No writes to log files
- **In-memory sort** — O(n log n) on each request, acceptable for < 5000 entries
- **File I/O** — Reads all log files on each request; consider caching for high frequency
- **System logs** — Only reads last 100 lines per system log file to avoid blocking

## Future Enhancements

- [ ] **Structured logging** — Migrate to JSON log format for better parsing
- [ ] **Real-time streaming** — WebSocket endpoint for live log tail
- [ ] **Log rotation** — Automatic rotation of app log files
- [ ] **Centralized storage** — Optional Elasticsearch/Loki integration
- [ ] **Alerting** — Error rate thresholds with notifications

## Related Files
- `internal/api/log_aggregator.go` — Main implementation
- `cmd/ParanoidX/main.go` — Route registration
- `dashboard/assets/js/admin.js` — Frontend integration
- `internal/auth/handlers.go` — Audit log integration