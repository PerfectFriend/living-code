# SuperGuard Online/Offline Indicator Color Logic

## Badge Variants

| Status | Badge Variant | CSS Class | Appearance |
|--------|--------------|-----------|------------|
| **online** | `success` | `bg-success text-white` | 🟢 Green with white text |
| **offline** | `destructive` | `bg-destructive text-white` | 🔴 Red with white text |

## Frontend Implementation (Actuators.tsx)

```tsx
// Online indicator
<Badge variant={isOnline ? 'success' : 'destructive'} className="flex items-center gap-1">
  {isOnline ? 'online' : 'offline'}
</Badge>

// Test logic - checks API response details
const isOnline = testResult.details?.online === true;
if (isOnline) {
  setActuatorState({ testState: 'success' });
} else {
  setActuatorState({ testState: 'fail' });
}
```

## Color Transition Rules

1. **Initial state**: Polling every 60 сек checks API `is_online` field
2. **Online → Offline**: Health monitor detects no response → bейдж переключается с `success` на `destructive`
3. **Offline → Online**: Repair sequence completes successfully → bейдж переключается с `destructive` на `success`
4. **Test result**: API returns `{ status: 'ok', details: { online: boolean } }` → `details.online === true` means success
5. **Fail state**: After 3 consecutive failed checks → Telegram alert + `fail` state

## Supported Variants

The `Badge` component supports these Tailwind-variant names:
- `default` - gray (fallback, not used for online/offline)
- `secondary` - lighter gray (not used)
- `destructive` - red for offline ✅
- `success` - green for online ✅
- `warning` - yellow (available but not used for this feature)
- `link` - blue link style (not used)

Use only `success` and `destructive` for online/offline status.