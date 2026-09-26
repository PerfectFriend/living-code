# Alarm Priority System (Sound State Machine)

## Overview
Implemented priority hierarchy for Oxrana page audio alerts: **ALARM (red) > WARNING (yellow) > ALL_CLEAR (green) > RADIO**

## Sound State Machine Implementation

```typescript
// Sound state tracking
const [soundState, setSoundState] = useState<'idle' | 'alarm' | 'warning' | 'all_clear'>('idle');
const activeSoundsRef = useRef<Set<string>>(new Set<string>());

// Priority evaluation on every site state change
useEffect(() => {
  if (!isFullscreen) return;

  const hasAlarms = sites.some(s => s.active_alarms > 0);
  const hasWarnings = sites.some(s => {
    const online = s.equipment_online ?? s.camera_count;
    const total = s.equipment_total ?? s.camera_count;
    return s.is_active && online < total && s.active_alarms === 0;
  });
  const allClear = sites.every(s => {
    const online = s.equipment_online ?? s.camera_count;
    const total = s.equipment_total ?? s.camera_count;
    return s.is_active && online === total && s.active_alarms === 0;
  });

  // Determine highest priority state
  let newState: 'idle' | 'alarm' | 'warning' | 'all_clear' = 'idle';
  if (hasAlarms) newState = 'alarm';
  else if (hasWarnings) newState = 'warning';
  else if (allClear && sites.some(s => s.is_active)) newState = 'all_clear';

  // Handle state transitions with priority logic
  if (newState !== soundState) {
    // Stop ALL previous sounds (priority preemption)
    alarmSoundRef.current?.pause(); if (alarmSoundRef.current) alarmSoundRef.current.currentTime = 0;
    warningSoundRef.current?.pause(); if (warningSoundRef.current) warningSoundRef.current.currentTime = 0;
    allClearSoundRef.current?.pause(); if (allClearSoundRef.current) allClearSoundRef.current.currentTime = 0;

    // Play new sound based on priority
    if (newState === 'alarm') {
      alarmSoundRef.current?.play().catch(() => {});
      activeSoundsRef.current.add('alarm');
    } else if (newState === 'warning') {
      warningSoundRef.current?.play().catch(() => {});
      activeSoundsRef.current.add('warning');
    } else if (newState === 'all_clear') {
      allClearSoundRef.current?.play().catch(() => {});
      activeSoundsRef.current.add('all_clear');
    }

    setSoundState(newState);
  }
}, [sites, isFullscreen, soundState]);

// Radio ONLY plays when NO alarms AND NO warnings
useEffect(() => {
  if (!radioRef.current) return;
  const hasAlarms = sites.some(s => s.active_alarms > 0);
  const hasWarnings = sites.some(s => {
    const online = s.equipment_online ?? s.camera_count;
    const total = s.equipment_total ?? s.camera_count;
    return s.is_active && online < total && s.active_alarms === 0;
  });
  const shouldPlayRadio = radioPlaying && !hasAlarms && !hasWarnings;
  if (shouldPlayRadio) radioRef.current.play().catch(() => {});
  else radioRef.current.pause();
}, [radioPlaying, sites]);
```

## Behavior Matrix
| Current State | New Event | Result |
|---------------|-----------|--------|
| Radio playing | Alarm triggered | Radio stops, alarm.mp3 plays |
| Radio playing | Equipment offline | Radio stops, warning.mp3 plays |
| Warning playing | Alarm triggered | Warning stops, alarm.mp3 plays (preempts) |
| Alarm playing | Alarm cleared | If warnings exist → warning.mp3; else if all clear → all_clear.mp3 → radio resumes |
| All clear | New alarm | All clear stops, alarm.mp3 plays |

## Key Implementation Notes
- **Preload**: All sounds loaded on component mount via `audio.load()`
- **State machine**: Single `soundState` tracks highest active priority
- **Clean transitions**: Previous sounds stopped + reset to 0 before new sound
- **Radio gate**: Independent effect that evaluates `!hasAlarms && !hasWarnings` condition
- **Fullscreen only**: Sounds only play when map is in fullscreen (user interaction)