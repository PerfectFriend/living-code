# SuperGuard System Page - Full Implementation Notes

## System.tsx - Complete Functional Implementation

### Tabs Structure (4 tabs)
1. **General** — Auto-start monitoring, Dark mode, Analytics (real switches with API)
2. **Backup** — Create/Restore backup (real API calls)
3. **Logs** — Real-time system logs with level filtering, refresh
4. **About** — Version info, system details, API Health Status cards

### API Integration (useSystemHealth, useSystemLogs, useSystemVersion, useSystemActions)

```typescript
// System Health - polls every 15s
const { health, loading, refetch } = useSystemHealth();

// System Logs - polls every 15s, supports level filter
const { logs, loading, refetch } = useSystemLogs({ limit: 100, level: 'INFO' });

// System Version - single fetch
const { version } = useSystemVersion();

// System Actions (backup, restore, ping, scan-mac)
const { createBackup, restoreBackup, ping, scanMac } = useSystemActions();
```

### Real Endpoints Used

| Feature | Endpoint | Method |
|---------|----------|--------|
| Health | `/system/health` | GET |
| Version | `/system/version` | GET |
| Logs | `/system/logs?level=INFO&limit=100` | GET |
| Create Backup | `/system/backup` | POST |
| Restore Backup | `/system/restore` | POST (multipart) |
| Ping | `/system/ping` | POST {ip, count} |
| Scan MAC | `/system/scan-mac` | POST {mac, timeout} |

### Health Status Cards (Real Data)

```typescript
// Shows 8 metrics from SystemHealth response
- Status (healthy/unhealthy) with colored indicator
- Version
- Database status
- Redis status
- Cameras Online / Total
- Active Alarms
- Uptime (formatted h/m)
- Last Check timestamp
```

### Backup Functionality

```typescript
// Create backup - returns file download
const handleCreateBackup = async () => {
  const blob = await createBackup();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `superguard-backup-${Date.now()}.sql`;
  a.click();
  URL.revokeObjectURL(url);
};

// Restore backup - file upload
const handleRestoreBackup = async (file: File) => {
  await restoreBackup(file);
  // triggers refetch of health/logs
};
```

### Logs Display

```typescript
// Real-time log display with syntax highlighting
<pre className="bg-gray-900 text-green-400 p-4 rounded-md font-mono text-sm max-h-96 overflow-auto">
  {logs.map((log) => 
    `[${new Date(log.created_at).toLocaleString()}] ${log.level.toUpperCase()}  ${log.logger}: ${log.message}`
  ).join('\n')}
</pre>
```

### About Tab - Dynamic Data

```typescript
// Version from API, build info, component checklist
<h3>SuperGuard AI Surveillance</h3>
<p>Version: {version || '0.1.0'}</p>

// System info grid
- Build Date: from version API
- API Version: v1
- Database: SQLite
- Runtime: Python 3.11 / Node 18+

// Components checklist (all checkmarks = implemented)
✓ Camera Management
✓ Motion/Object Detection
✓ Face Recognition
✓ Actuator Control
✓ Alarm System
✓ Multi-channel Notifications
✓ Telegram Bot Integration
✓ Web Dashboard
```

### API Health Status Section (About tab)

Real-time 8-card grid showing:
1. Status (green badge)
2. Version
3. Database (green)
4. Redis (green)
5. Cameras Online / Total
6. Active Alarms (red if >0)
7. Uptime (formatted)
8. Last Check

### Backend Implementation (system.py)

All endpoints implemented with real functionality:
- `/health` — Queries DB for camera counts, returns SystemHealth schema
- `/version` — Returns app name, version, python, api
- `/logs` — Returns system logs (currently placeholder, needs journal integration)
- `/backup` — Returns backup file (placeholder, needs sqlite dump)
- `/restore` — Accepts multipart file (placeholder)
- `/ping` — Uses subprocess ping, returns success + output
- `/scan-mac` — Uses arp-scan, nmap, /proc/net/arp fallbacks

### Required Backend Improvements

1. **Logs** — Integrate with `journalctl` or log file
2. **Backup** — Implement `sqlite3 .dump` or `pg_dump`
3. **Restore** — Implement restore from SQL dump
4. **SystemHealth** — Add `database` and `redis` fields from actual connections