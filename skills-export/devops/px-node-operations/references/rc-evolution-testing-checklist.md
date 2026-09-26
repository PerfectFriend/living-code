# RC Evolution Testing Checklist (PXNode)

After each evolution cycle, run this verification to ensure all transport/bridge features work correctly.

## Prerequisites
```bash
# Get admin token
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)
```

## 1. Auth System
```bash
# Login
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}'

# Register (requires valid invite token)
curl -X POST http://localhost:8080/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"invite_token":"...","username":"test","password":"Pass#123"}'
```

## 2. Admin CRUD
```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/admin/invites
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/admin/users
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/admin/audit-logs
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/admin/system-logs
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/admin/stats
```

## 3. Transport / ParanoidX
```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/paranoidx/status
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/paranoidx/logs
curl -X PATCH -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"protocol":"vless","enabled":true}' http://localhost:8080/api/paranoidx/protocol
```

## 4. Bridge
```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/bridge/status
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/bridge/chain
curl -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/bridge/start
curl -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/bridge/protocol/toggle \
  -H "Content-Type: application/json" -d '{"vpn_type":"vpn1","protocol":"wireguard","enabled":true}'
```

## 5. Config / Tor / System
```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/config/list
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/tor/test-client
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/transport/info
```

## 6. Pages & Static Protection
```bash
curl http://localhost:8080/login
curl http://localhost:8080/transport
curl http://localhost:8080/dashboard/              # should be 401
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/dashboard/  # should be 200
```

## Expected Results (as of RC Complete)
- **63/64 tests pass** (98.4%)
- Only failure: `/api/auth/refresh` requires `refresh_token` in body
- All transport/bridge endpoints functional
- Static file protection working
- Admin CRUD fully operational

## Tested Endpoints Summary
| Category | Endpoints | Pass/Fail |
|----------|-----------|-----------|
| Auth | 13 | 12/13 |
| Admin CRUD | 6 | 6/6 |
| User | 3 | 3/3 |
| ParanoidX | 3 | 3/3 |
| Bridge | 10 | 10/10 |
| Config | 8 | 8/8 |
| Tor | 4 | 4/4 |
| Transport | 4 | 4/4 |
| System | 5 | 5/5 |
| Pages | 5 | 5/5 |
| Static Protection | 2 | 2/2 |
| **TOTAL** | **64** | **63/64 (98.4%)** |