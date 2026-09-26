# WebSocket Alarm Event Format

The SuperGuard backend sends alarm events over WebSocket connections to `/ws/{site_id}` with the following JSON structure:

## Alarm Triggered Event
```json
{
  "type": "alarm.triggered",
  "payload": {
    "alarm_id": "uuid-string",
    "site_id": "uuid-string",
    "timestamp": "ISO 8601 timestamp",
    "triggered_by": "camera|actuator|detector|manual",
    "triggered_by_id": "device-uuid-or-null",
    "severity": "low|medium|high|critical",
    "description": "Human readable alarm description"
  }
}
```

## Alarm Resolved Event
```json
{
  "type": "alarm.resolved",
  "payload": {
    "alarm_id": "uuid-string",
    "site_id": "uuid-string",
    "timestamp": "ISO 8601 timestamp",
    "resolved_by": "user-id-or-null",
    "resolution_note": "Optional note about resolution"
  }
}
```

## Alarm Acknowledged Event
```json
{
  "type": "alarm.acknowledged",
  "payload": {
    "alarm_id": "uuid-string",
    "site_id": "uuid-string",
    "timestamp": "ISO 8601 timestamp",
    "acknowledged_by": "user-id-or-null"
  }
}
```

## Connection Notes
- The WebSocket URL requires authentication via JWT token in query parameter: `?token=<jwt>`
- Connection should be established only for sites that have coordinates (to display on map)
- Each site should have its own WebSocket connection (not shared)
- Implement heartbeat/ping-pong to detect stale connections
- On reconnection, the client should re-subscribe to alarm events for active sites