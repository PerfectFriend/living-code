# Actuators Page — Advanced Pattern (State Machine for Test Button)

## Overview
Complete implementation of the actuators management page with:
- Single ON/OFF toggle button (synced with `last_status`)
- Test button with 5-state machine
- MAC address search with blinking progress indicator
- Backend API endpoints for ping and MAC scanning
- **Real-time state sync**: ON/OFF command → refetch after 2.5s
- **Auto-polling every 60s**: ping → if online, fetch actual Tuya state

## Frontend Pattern (React + TypeScript)

```typescript
function ActuatorsPage({ push, confirm, locale }) {
  // Test state machine per actuator
  const [testStates, setTestStates] = useState<Record<string, {
    state: 'idle' | 'pinging' | 'passed' | 'searching' | 'failed';
    progress: number
  }>>({});

  // Auto-poll: ping every 60s, then fetch actual state if online
  useEffect(() => {
    if (!selectedSite || !data) return;
    const interval = setInterval(async () => {
      for (const act of data) {
        if (!act.config?.ip) continue;
        try {
          const pingRes = await systemApi.ping(act.config.ip, 1);
          if (pingRes.success) {
            // Ping OK - now get actual state from Tuya
            const stateRes = await actuatorsApi.test(selectedSite, act.id);
            if (stateRes.details?.online !== undefined) {
              await refetch();
            }
          }
        } catch (e) {
          // Silently ignore polling errors
        }
      }
    }, 60000);
    return () => clearInterval(interval);
  }, [selectedSite, data, refetch]);

  // Single ON/OFF toggle button (synced with last_status)
  const getToggleButton = (act) => {
    const isOn = act.last_status === true;
    return (
      <button
        className="btn"
        onClick={() => handleToggle(act)}
        disabled={!act.is_online}
        style={{
          fontSize: '16px', padding: '14px 28px', fontWeight: 'bold',
          background: isOn ? 'var(--green)' : 'var(--red)',
          color: 'white', border: 'none', borderRadius: '8px', 
          minWidth: '130px', textAlign: 'center'
        }}
      >
        {isOn ? '⚡ ON' : '⭘ OFF'}
      </button>
    );
  };

  // ON/OFF handler: send command → wait 2.5s → refetch to sync with device
  const handleToggle = async (act) => {
    const newState = !act.last_status;
    try {
      await actuatorsApi.command(selectedSite, act.id, newState ? 'on' : 'off');
      push(`${t(locale, 'actuators.title')} ${newState ? t(locale, 'common.on') : t(locale, 'common.off')}`, 'success');
      setTimeout(() => refetch(), 2500);  // Sync with actual device state
    } catch (e: any) {
      push(e.message || t(locale, 'common.error'), 'error');
    }
  };

  // Test button with 5-state machine (FIXED SIZE - never changes)
  const getTestButton = (act) => {
    const testState = testStates[act.id];
    const baseStyle = { fontSize: '14px', padding: '10px 18px', minWidth: '140px', textAlign: 'center' as const };
    if (!testState || testState.state === 'idle') {
      return <button className="btn btn-secondary" onClick={() => handleTest(act)} style={baseStyle}>🧪 {t(locale, 'common.test')}</button>;
    }
    if (testState.state === 'pinging') return <button className="btn btn-info" disabled style={baseStyle}>🔄 PING...</button>;
    if (testState.state === 'passed') return <button className="btn btn-success" disabled style={{ ...baseStyle, background: 'var(--green)', color: 'white' }}>✅ PASSED</button>;
    if (testState.state === 'searching') {
      const color = testState.progress % 2 === 0 ? 'var(--orange)' : 'var(--red)';
      return <button className="btn" disabled style={{ ...baseStyle, background: color, color: 'white' }}>🔍 SEARCHING {testState.progress}s</button>;
    }
    if (testState.state === 'failed') return <button className="btn btn-danger" disabled style={baseStyle}>❌ FAILED</button>;
    return null;
  };

  // Test handler: ping → if fail, MAC scan (30 attempts, 1/sec)
  const handleTest = async (act) => {
    const actId = act.id;
    const mac = act.config?.mac?.toLowerCase();
    const ip = act.config?.ip;

    setTestStates(prev => ({ ...prev, [actId]: { state: 'pinging', progress: 0 } }));
    push(`Testing ${act.name}...`, 'info');

    try {
      const res = await actuatorsApi.test(selectedSite, actId);
      if (res.status === 'ok') {
        setTestStates(prev => ({ ...prev, [actId]: { state: 'passed', progress: 100 } }));
        push('PASSED', 'success');
        setTimeout(() => setTestStates(prev => { const n = {...prev}; delete n[actId]; return n; }), 5000);
        refetch();
        return;
      }
    } catch (e) { /* fallback to MAC scan */ }

    if (mac) {
      await searchByMac(actId, mac, ip, push, locale, refetch, setTestStates);
    } else {
      setTestStates(prev => ({ ...prev, [actId]: { state: 'failed', progress: 0 } }));
      push('FAILED - No MAC', 'error');
    }
  };

  // MAC search: 30 attempts, 1/sec, blinks yellow/red
  async function searchByMac(actId, mac, currentIp, push, locale, refetch, setTestStates) {
    setTestStates(prev => ({ ...prev, [actId]: { state: 'searching', progress: 0 } }));
    for (let attempt = 1; attempt <= 30; attempt++) {
      setTestStates(prev => ({ ...prev, [actId]: { state: 'searching', progress: attempt } }));
      push(`Searching ${actId.slice(0,8)}... ${attempt}/30`, 'info');
      
      // Try system API scan-mac endpoint
      const res = await fetch('/api/v1/system/scan-mac', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mac, timeout: 2000 })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.ip) {
          // Found! Update actuator config with new IP
          await actuatorsApi.update(selectedSite, actId, { config: { ...{}, ip: data.ip } });
          setTestStates(prev => ({ ...prev, [actId]: { state: 'passed', progress: 100 } }));
          push(`Found at ${data.ip}`, 'success');
          refetch();
          setTimeout(() => setTestStates(prev => { const n = {...prev}; delete n[actId]; return n; }), 5000);
          return;
        }
      }
      await new Promise(r => setTimeout(r, 1000));
    }
    setTestStates(prev => ({ ...prev, [actId]: { state: 'failed', progress: 0 } }));
    push('Device not found after 30s', 'error');
  }
}
```

## Layout Improvements (Responsive Header)

```tsx
<div className="header-actions" style={{ 
  display: 'flex', gap: '12px', alignItems: 'center', 
  flexWrap: 'nowrap', width: '100%', maxWidth: '100%' 
}}>
  <Select
    value={selectedSite}
    onChange={e => setSelectedSite(e.target.value)}
    style={{ flex: '0 0 50%', minWidth: '200px', maxWidth: '50%' }}
  >
    <option value="">{t(locale, 'actuators.select_site')}</option>
    {siteList?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
  </Select>
  <div style={{ flex: '0 0 50%', display: 'flex', justifyContent: 'center', minWidth: '180px' }}>
    <button
      className="btn btn-primary"
      disabled={!selectedSite}
      onClick={() => { setEditAct(null); setShowForm(true); }}
      style={{ maxWidth: '100%' }}
    >
      {t(locale, 'common.add')} {t(locale, 'actuators.title').toLowerCase()}
    </button>
  </div>
</div>
```

## Responsive Grid (Panels Wide Enough)

```tsx
<div className="actuator-grid" style={{ 
  display: 'grid', 
  gridTemplateColumns: 'repeat(auto-fill, minmax(420px, 1fr))', 
  gap: '16px' 
}}>
  <div key={a.id} className="actuator-card" style={{ minWidth: '400px' }}>
    <div className="actuator-header" style={{ 
      display: 'flex', justifyContent: 'space-between', 
      alignItems: 'center', marginBottom: '12px' 
    }}>
      <h3 style={{ margin: 0 }}>🔌 {a.name}</h3>
      {getStatusBadge(a)}
    </div>
    <div className="actuator-body">
      {/* controls with flexShrink: 0 on icons */}
      <div className="actuator-controls" style={{ 
        display: 'flex', gap: '12px', flexWrap: 'wrap', 
        alignItems: 'center', marginTop: '12px' 
      }}>
        {getToggleButton(a)}
        {getTestButton(a)}
        <button className="btn-icon" style={{ fontSize: '24px', width: '44px', height: '44px', flexShrink: 0 }}>✏️</button>
        <button className="btn-icon danger" style={{ fontSize: '24px', width: '44px', height: '44px', flexShrink: 0 }}>🗑️</button>
      </div>
    </div>
  </div>
</div>
```

## Backend API Endpoints (FastAPI)

### POST /api/v1/system/ping
```python
class PingRequest(BaseModel):
    ip: str
    count: int = 3

@router.post("/ping")
async def ping(request: PingRequest = Body(...), user=Depends(get_current_user)):
    import subprocess
    try:
        result = subprocess.run(
            ["ping", "-c", str(request.count), "-W", "2", request.ip],
            capture_output=True, text=True, timeout=10
        )
        success = result.returncode == 0
        return {
            "success": success,
            "output": result.stdout,
            "error": result.stderr if not success else None
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Ping timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)}
```

### POST /api/v1/system/scan-mac
```python
class ScanMacRequest(BaseModel):
    mac: str
    timeout: int = 2000

@router.post("/scan-mac")
async def scan_mac(request: ScanMacRequest = Body(...), user=Depends(get_current_user)):
    mac = request.mac.lower().replace(':', '-').replace('-', ':')
    timeout = request.timeout
    
    import subprocess
    # Try arp-scan first
    try:
        result = subprocess.run(
            ["arp-scan", "--localnet", "--quiet"],
            capture_output=True, text=True, timeout=timeout/1000 + 5
        )
        for line in result.stdout.split('\n'):
            if mac in line.lower():
                parts = line.split()
                if len(parts) >= 2:
                    return {"ip": parts[0], "mac": parts[1]}
    except: pass
    
    # Try nmap as fallback
    try:
        result = subprocess.run(
            ["nmap", "-sn", "-n", "192.168.1.0/24"],
            capture_output=True, text=True, timeout=timeout/1000 + 10
        )
        current_ip = None
        for line in result.stdout.split('\n'):
            if "Nmap scan report for" in line:
                current_ip = line.split()[-1]
            elif "MAC Address:" in line and mac.lower() in line.lower():
                return {"ip": current_ip, "mac": mac}
    except: pass
    
    # Try /proc/net/arp
    try:
        with open("/proc/net/arp", "r") as f:
            for line in f:
                if mac.lower() in line.lower():
                    parts = line.split()
                    if len(parts) >= 4:
                        return {"ip": parts[0], "mac": parts[3]}
    except: pass
    
    return {"error": "Device not found"}
```

## Dependencies
```bash
sudo apt-get install arp-scan nmap
```

## i18n Keys Added
```typescript
// EN
'actuators.test': 'Test',
'actuators.searching': 'Searching',
'actuators.found': 'Found at',
'actuators.not_found': 'Device not found after 30s',

// RU 
'actuators.test': 'Тест',
'actuators.searching': 'Поиск',
'actuators.found': 'Найден по IP',
'actuators.not_found': 'Устройство не найдено за 30с',

// ES
'actuators.test': 'Probar',
'actuators.searching': 'Buscando',
'actuators.found': 'Encontrado en IP',
'actuators.not_found': 'Dispositivo no encontrado tras 30s',
```

## Usage Notes
- Edit/delete icons enlarged 2x (24px, 44x44px)
- Test button auto-resets after 5 seconds on success
- MAC search blinks yellow/red every second (visual progress)
- On MAC found: updates actuator config with new IP automatically
- **NEW**: Toggle button sends real Tuya command, refetches after 2.5s
- **NEW**: Auto-poll every 60s pings IP → if reachable, fetches actual state via test endpoint
- **NEW**: Fixed button sizes (toggle 130px, test 140px min-width) — layout never shifts
- **NEW**: Site selector 50% width, Add button 50% width in same row, responsive
- **NEW**: Panels min-width 400px/grid minmax(420px) — controls never overflow
- Requires system python3 for ARP table access (not venv)