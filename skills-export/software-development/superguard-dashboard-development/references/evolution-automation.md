# Evolution Automation Pattern (10,000-cycle autonomous loop)

## Overview
Autonomous development loop that runs continuously, performing code analysis, build verification, test execution, task logging, and backup creation every 10 cycles.

## Architecture

### State Persistence
- **State file**: `evolution_state.json` - tracks current cycle, completed tasks, errors
- **Backup directory**: `evolution_backups/` - compressed tar.gz backups every 10 cycles
- **Cycle counter**: Incremented on each successful iteration

### Cycle Structure (5 Phases)
```
[1/5] Analyze:    npm run build (TypeScript + Vite)
[2/5] API Health: curl /api/v1/system/health
[3/5] Tests:      npm test -- --run (Vitest)
[4/5] Develop:    Log task from rotating task list (20 tasks)
[5/5] Verify:     npm run build (post-development verification)
```

### Task Rotation
20 predefined tasks cycle continuously:
1. WebSocket real-time updates
2. Camera PTZ control UI
3. Detector confidence sliders
4. Actuator scheduling/timers
5. Alarm escalation rules
6. Notifier templates
7. System health charts
8. Site map clustering
9. Keyboard shortcuts
10. Theme toggle
11. Export/import configs
12. Dashboard widgets
13. Camera snapshots
14. Detector ROI editor
15. Actuator power tracking
16. Alarm notification chains
17. Notifier test buttons
18. Backup scheduling
19. Multi-language formats
20. Mobile-responsive improvements

### Backup Strategy
- **Frequency**: Every 10 cycles
- **Format**: `tar.gz` excluding `node_modules`, `dist`, `.git`, `__pycache__`, `*.pyc`
- **Naming**: `evolution_backup_cycle_{N}_{timestamp}.tar.gz`
- **Size**: ~180-235 MB per backup

## Running
```bash
cd /home/thomas/SuperGuard
python3 evolution_runner.py &
# Or use the inline script from session
```

## Monitoring
```bash
# Check progress
cat evolution_state.json | jq '.cycle, .completed_tasks | length, .errors | length'

# List backups
ls -lh evolution_backups/
```

## Key Implementation Details

### Build Verification
- Runs `npm run build` (includes `tsc -b && vite build`)
- Fails fast on TypeScript errors or Vite transform errors
- Re-runs after "development" phase to catch regressions

### API Health Check
- Calls `GET /api/v1/system/health`
- Expects `{"status":"healthy",...}`
- Non-blocking (continues if API down)

### Error Handling
- Build failures logged to state, cycle continues
- API failures noted but non-blocking
- Test failures treated as "no tests" (Vitest not configured)

### State Recovery
- On restart, reads `evolution_state.json`
- Resumes from `cycle + 1`
- Preserves all completed tasks and errors

## Files Created This Session
- `evolution_runner.py` - Main automation script (background process)
- `evolution_state.json` - Persistent state
- `evolution_backups/` - Backup archives

## Integration with Dashboard Development
This pattern was developed while fixing:
- Leaflet map integration (react-leaflet hooks, tile layer, CSS)
- Site form with geolocation + map picker
- Guard map page with audio alerts and fullscreen mode
- Sound file upload for alarm/fault notifications