# Frontend Test Button Pattern (React/TypeScript)

## State Structure
```typescript
const [testStates, setTestStates] = useState<
  Record<string, { state: 'idle' | 'pinging' | 'passed' | 'searching' | 'failed'; progress: number }>
>({});
```

## Button Rendering (Identical Sizing)
```typescript
const baseStyle = {
  fontSize: '16px',
  padding: '14px 28px',
  fontWeight: 'bold',
  border: 'none',
  borderRadius: '8px',
  minWidth: '130px',
  textAlign: 'center' as const
};

const getTestButton = (act: any) => {
  const testState = testStates[act.id];
  
  if (!testState || testState.state === 'idle') {
    return (
      <button className="btn btn-secondary" onClick={() => handleTest(act)} style={baseStyle}>
        🧪 {t(locale, 'common.test')}
      </button>
    );
  }
  
  if (testState.state === 'pinging') {
    return <button className="btn btn-info" disabled style={baseStyle}>🔄 PING...</button>;
  }
  
  if (testState.state === 'passed') {
    return (
      <button className="btn btn-success" disabled style={{ ...baseStyle, background: 'var(--green)', color: 'white' }}>
        ✅ PASSED
      </button>
    );
  }
  
  if (testState.state === 'searching') {
    const color = testState.progress % 2 === 0 ? 'var(--orange)' : 'var(--red)';
    return (
      <button className="btn" disabled style={{ ...baseStyle, background: color, color: 'white' }}>
        🔍 SEARCHING {testState.progress}s
      </button>
    );
  }
  
  if (testState.state === 'failed') {
    // Auto-reset handled by useEffect
    return <button className="btn btn-danger" disabled style={baseStyle}>❌ FAILED</button>;
  }
  
  return null;
};
```

## Auto-Reset useEffect (Correct Pattern)
```typescript
// Auto-reset failed test state after 5 seconds
useEffect(() => {
  const failedActuators = Object.entries(testStates).filter(([, v]) => v.state === 'failed');
  if (failedActuators.length === 0) return;
  
  const timer = setTimeout(() => {
    setTestStates(prev => {
      const n = { ...prev };
      failedActuators.forEach(([id]) => delete n[id]);
      return n;
    });
  }, 5000);
  
  return () => clearTimeout(timer);  // Cleanup on dependency change or unmount
}, [testStates]);
```

## Key Principles
1. **Never put setTimeout in render** — creates new timers on every render
2. **useEffect watches state** — triggers only when `testStates` changes
3. **Cleanup function** — `clearTimeout` prevents stale timers
4. **Filter before timer** — only creates timer when there are actually failed states
5. **Delete key from object** — returns to `idle` state (no key = idle)

## Toggle Button (Matching Size)
```typescript
const getToggleButton = (act: any) => {
  const isOn = act.last_status === true;
  return (
    <button
      className="btn"
      onClick={() => handleToggle(act)}
      disabled={!act.is_online}
      style={{
        fontSize: '16px',
        padding: '14px 28px',
        fontWeight: 'bold',
        background: isOn ? 'var(--green)' : 'var(--red)',
        color: 'white',
        border: 'none',
        borderRadius: '8px',
        minWidth: '130px',
        textAlign: 'center',
      }}
    >
      {isOn ? '⚡ ON' : '⭘ OFF'}
    </button>
  );
};
```

## Handle Toggle (Command + Sync)
```typescript
const handleToggle = async (act: any) => {
  const newState = !act.last_status;
  try {
    await actuatorsApi.command(selectedSite, act.id, newState ? 'on' : 'off');
    // Wait 2-3s then refetch to sync with actual device state
    setTimeout(() => refetch(), 2500);
  } catch (e: any) {
    push(e.message || t(locale, 'common.error'), 'error');
  }
};
```

## Handle Test (Ping + Actual State)
```typescript
const handleTest = async (act: any) => {
  const actId = act.id;
  setTestStates(prev => ({ ...prev, [actId]: { state: 'pinging', progress: 0 } }));
  
  try {
    const res = await actuatorsApi.test(selectedSite, actId);
    if (res.status === 'ok') {
      setTestStates(prev => ({ ...prev, [actId]: { state: 'passed', progress: 100 } }));
      // Update actual state immediately from response
      if (res.actual_state !== undefined) {
        await refetch();
      }
      // Auto-reset handled by useEffect (passed -> idle after 5s via timer)
      return;
    }
  } catch (e) {
    // API test failed, will fall through to MAC search
  }
  
  // MAC search logic...
};
```