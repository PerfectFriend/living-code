# API Endpoint Map — SuperGuard API v1

Base URL: `http://127.0.0.1:8080/api/v1`

All endpoints require `Authorization: Bearer <access_token>` header.

## Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | Login, returns access_token + refresh_token |
| POST | `/auth/refresh` | Refresh access token using refresh_token |
| GET | `/auth/me` | Current user info |

## Sites
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sites` | List all sites |
| POST | `/sites` | Create site |
| GET | `/sites/{id}` | Get site |
| PATCH | `/sites/{id}` | Update site |
| DELETE | `/sites/{id}` | Delete site |
| GET | `/sites/{id}/dashboard` | Aggregated dashboard data for site |

## Cameras
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sites/{siteId}/cameras` | List cameras |
| POST | `/sites/{siteId}/cameras` | Create camera |
| GET | `/sites/{siteId}/cameras/{id}` | Get camera |
| PATCH | `/sites/{siteId}/cameras/{id}` | Update camera |
| DELETE | `/sites/{siteId}/cameras/{id}` | Delete camera |
| POST | `/sites/{siteId}/cameras/{id}/test` | Test camera connection |
| GET | `/sites/{siteId}/cameras/{id}/bindings` | Get detector bindings |
| POST | `/sites/{siteId}/cameras/{id}/bindings` | Create detector binding |
| PATCH | `/sites/{siteId}/cameras/{id}/zone` | Update detection zone |
| POST | `/sites/{siteId}/cameras/discover` | Discover ONVIF cameras |

## Detectors
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sites/{siteId}/detectors` | List detectors |
| POST | `/sites/{siteId}/detectors` | Create detector |
| GET | `/sites/{siteId}/detectors/{id}` | Get detector |
| PATCH | `/sites/{siteId}/detectors/{id}` | Update detector |
| DELETE | `/sites/{siteId}/detectors/{id}` | Delete detector |
| POST | `/sites/{siteId}/detectors/{id}/test` | Test detector on frame |

## Actuators
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sites/{siteId}/actuators` | List actuators |
| POST | `/sites/{siteId}/actuators` | Create actuator |
| GET | `/sites/{siteId}/actuators/{id}` | Get actuator |
| PATCH | `/sites/{siteId}/actuators/{id}` | Update actuator |
| DELETE | `/sites/{siteId}/actuators/{id}` | Delete actuator |
| POST | `/sites/{siteId}/actuators/{id}/command` | Send command (on/off/toggle) |
| POST | `/sites/{siteId}/actuators/{id}/test` | Test actuator |

## Alarms
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sites/{siteId}/alarms` | List alarms (with filters) |
| GET | `/sites/{siteId}/alarms/{id}` | Get alarm |
| POST | `/sites/{siteId}/alarms/{id}/ack` | Acknowledge alarm |
| POST | `/sites/{siteId}/alarms/{id}/silence` | Silence alarm |
| GET | `/sites/{siteId}/alarms/{id}/media` | Get alarm media (snapshots/video) |

## Notifiers
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/sites/{siteId}/notifiers` | List notifiers |
| POST | `/sites/{siteId}/notifiers` | Create notifier |
| DELETE | `/sites/{siteId}/notifiers/{id}` | Delete notifier |
| POST | `/sites/{siteId}/notifiers/{id}/test` | Send test notification |

## System
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/system/health` | Health status (DB, Redis, cameras, alarms) |
| GET | `/system/version` | Version info |
| GET | `/system/logs` | Recent logs |
| POST | `/system/backup` | Create backup |
| POST | `/system/restore` | Restore from backup |

## WebSocket
| Protocol | Endpoint | Description |
|----------|----------|-------------|
| WS | `/api/v1/ws?token=<access_token>` | Real-time events (alarm, camera_status, actuator_status) |

### WS Message Format
```json
{
  "type": "alarm",
  "alarm": { "id": "...", "site_id": "...", "camera_id": "...", "detection_class": "person", "confidence": 0.85, "state": "active" }
}
```

## Quick Test Commands
```bash
# Get token
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@superguard.com","password":"testpass123"}' | jq -r .access_token)

# Test all endpoints
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/sites
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/sites/<site_id>/cameras
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/sites/<site_id>/detectors
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/sites/<site_id>/actuators
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/sites/<site_id>/alarms
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/sites/<site_id>/notifiers
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/system/health
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/system/version
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8080/api/v1/system/logs
```