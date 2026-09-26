# Actuator Dashboard Patterns & Debugging

## Actuator Control UI Pattern

### Single Toggle Button (ON/OFF)
```tsx
const getToggleButton = (act: any) => {
  const isOn = act.last_status === true;
  return (
    <button
      className="btn"
      onClick={() => handleToggle(act)}
      disabled={!act.is_online}
      style={{
        fontSize: '16px',
        padding: '12px 24px',
        fontWeight: 'bold',
        background: isOn ? 'var(--green)' : 'var(--red)',
        color: 'white',
        border: 'none',
        borderRadius: '8px',
        minWidth: '100px'
      }}
    >
      {isOn ? '⚡ ON' : '⭘ OFF'}
    </button>
  );
};
```

**Key points:**
- One button, not two (no separate ON/OFF buttons)
- Color reflects actual state: green=ON, red=OFF
- Syncs with `last_status` from API
- Disabled when `!is_online`

### Test Button State Machine
```tsx
type TestState = 'idle' | 'pinging' | 'passed' | 'searching' | 'failed';

const getTestButton = (act: any) => {
  const testState = testStates[act.id];
  
  if (!testState || testState.state === 'idle') {
    return <button className="btn btn-secondary" onClick={() => handleTest(act)}>🧪 Test</button>;
  }
  if (testState.state === 'pinging') {
    return <button className="btn btn-info" disabled>🔄 PING...</button>;
  }
  if (testState.state === 'passed') {
    return <button className="btn btn-success" disabled style={{background: 'var(--green)'}}>✅ PASSED</button>;
  }
  if (testState.state === 'searching') {
    const color = testState.progress % 2 === 0 ? 'var(--orange)' : 'var(--red)';
    return <button className="btn" disabled style={{background: color}}>🔍 SEARCHING {testState.progress}s</button>;
  }
  if (testState.state === 'failed') {
    return <button className="btn btn-danger" disabled>❌ FAILED</button>;
  }
  return null; // Important: explicit return for all paths
};
```

**State flow:**
```
idle → pinging → passed (5s auto-clear)
           ↓
         failed → searching (30s, 1 attempt/sec, blink yellow/red)
                       ↓
                     passed (if found) / failed (if timeout)
```

### Icon Button Sizing
```tsx
<button className="btn-icon" style={{ fontSize: '24px', width: '44px', height: '44px' }}>✏️</button>
<button className="btn-icon danger" style={{ fontSize: '24px', width: '44px', height: '44px' }}>🗑️</button>
```
2x larger than default for better touch targets.

## API Endpoints for Actuator Health

### POST /api/v1/system/ping
```python
class PingRequest(BaseModel):
    ip: str
    count: int = 3

@router.post("/ping")
async def ping(request: PingRequest = Body(...), user=Depends(get_current_user)):
    result = subprocess.run(
        ["ping", "-c", str(request.count), "-W", "2", request.ip],
        capture_output=True, text=True, timeout=10
    )
    return {"success": result.returncode == 0, "output": result.stdout}
```

### POST /api/v1/system/scan-mac
```python
class ScanMacRequest(BaseModel):
    mac: str
    timeout: int = 2000

@router.post("/scan-mac")
async def scan_mac(request: ScanMacRequest = Body(...), user=Depends(get_current_user)):
    mac = request.mac.lower().replace(':', '-').replace('-', ':')
    
    # 1. arp-scan
    # 2. nmap fallback
    # 3. /proc/net/arp fallback
    return {"ip": found_ip, "mac": mac} or {"error": "Device not found"}
```

**Dependencies:** `sudo apt-get install -y arp-scan nmap`

## Debugging Checklist

### TypeScript Parse Errors
- **Symptom:** `[PARSE_ERROR] Expected ',' or ')' but found '}'`
- **Cause:** Missing closing `)` for `return (` in arrow function
- **Fix:** Add `);` after JSX return block

```tsx
// WRONG
const fn = () => {
  return (
    <div>...</div>
  );
};

// CORRECT
const fn = () => {
  return (
    <div>...</div>
  );
};
```

### Vite HMR Overlay Errors
- Kill existing dev server: `lsof -ti:5173 | xargs kill -9`
- Restart: `npm run dev -- --host 0.0.0.0 --port 5173`
- TypeScript check: `npx tsc --noEmit` (catches errors before Vite)

### API Integration Tests
```bash
# Get token
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login -H "Content-Type: application/json" -d '{"email":"test@superguard.com","password":"testpass123"}' | python3 -c "import sys, json; d=json.load(sys.stdin); print(d['access_token'])")

# Test ping
curl -s -H "Authorization: Bearer $TOKEN" -X POST http://localhost:8080/api/v1/system/ping -H "Content-Type: application/json" -d '{"ip":"192.168.1.129","count":3}'

# Test MAC scan
curl -s -H "Authorization: Bearer $TOKEN" -X POST http://localhost:8080/api/v1/system/scan-mac -H "Content-Type: application/json" -d '{"mac":"d8:c8:0c:d6:63:51","timeout":5000}'

# Test actuator command
curl -s -H "Authorization: Bearer $TOKEN" -X POST http://localhost:8080/api/v1/sites/{site_id}/actuators/{act_id}/command -H "Content-Type: application/json" -d '{"action":"on"}'
```

### Common Issues
1. **Second actuator not visible** → Check MAC in ARP table: `ip neigh | grep <mac>`, update API config with found IP
2. **Dashboard white screen** → Check Vite console for parse errors, run `npx tsc --noEmit`
3. **Test button stuck** → Verify `return null` at end of `getTestButton` for exhaustive matching
4. **Button text not updating** → Ensure `last_status` is updated by backend after command