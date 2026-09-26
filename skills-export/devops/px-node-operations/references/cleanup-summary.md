# PXNode RC Evolution - Cleanup Summary

## What Was Removed (Isle/Economy Legacy)

The following components were completely removed as they were "Island/Isle" legacy code not related to the transport/bridge stack:

### Backend Handlers (deleted)
- `internal/api/economy_handler.go` — Silver price oracle, state, rates (ALL HARDCODED)
- `internal/api/token_handler.go` — Token CRUD, balances
- `internal/api/ext_wallet_handler.go` — External wallet CRUD

### Backend Stores (deleted)
- `internal/store/token_store.go` — Token store + Top-10 seed data
- `internal/store/extwallet_store.go` — External wallet store
- `internal/store/dao.go` — DAO governance, proposals, banknotes

### Frontend (deleted)
- `dashboard/pages/wallet.html` — Wallet page with Silver price, tokens, external wallets
- `dashboard/assets/js/main.js` — Main.js with wallet/economy rendering

### Docker (deleted)
- `docker/auditor-dashboard.html` — Auditor dashboard with banknotes
- `docker/dashboard.html` — Old dashboard with drag-drop VPN config

### App HTML (cleaned)
- `cmd/ParanoidX/app.html` — Removed "Silver-backed digital currency on TON", "ARGENTUM", "70% Silver", "Backing Ratio"

## What Remains (Transport/Bridge Only)

| Component | Status |
|-----------|--------|
| Auth (login, register, PIN, session lock, backoff, rate limiter) | ✅ KEPT |
| Admin CRUD (invites, users, audit, system logs, stats) | ✅ KEPT |
| ParanoidX monitoring (status, logs, protocol toggle) | ✅ KEPT |
| Bridge (VPN1→VPN2→Tor chain, config management) | ✅ KEPT |
| Config management (list, upload, use, delete, import, auto, scan, fetch) | ✅ KEPT |
| Tor (backup/restore keys, test client, onion check) | ✅ KEPT |
| Transport (info, health, status, send) | ✅ KEPT |
| Pages (login, register, pin-setup, unlock, transport) | ✅ KEPT |
| Static protection (/dashboard/ requires auth) | ✅ KEPT |

## Architecture After Cleanup

```
PXNode (Single Go Binary ~11MB)
├── Auth: bcrypt + JWT + PIN + session lock + backoff + rate limiter
├── Transport: VPN1 → VPN2 → Tor chain management  
├── Bridge: config management, protocol toggle, health checks
├── ParanoidX: protocol status, logs, toggle
├── Admin: full CRUD invites/users/audit/system/stats
├── Config: file-based VPN config management
└── Tor: hidden service keys, connectivity test

SQLite: auth.db (users, sessions, login_attempts, audit_logs)
Dashboard: vanilla JS (dashboard.js, admin.js) - no frameworks
```

## Test Results After Cleanup
- **63/64 tests pass** (98.4%)
- Only failure: `/api/auth/refresh` requires `refresh_token` in body
- All transport/bridge endpoints functional
- Static file protection working
- Admin CRUD fully operational