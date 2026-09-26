# English Comments Added - PXNode RC Evolution

## Overview
All Go backend files and JavaScript dashboard files now have English comments explaining their purpose and functionality.

## Go Files Updated

### `internal/api/paranoidx_handler.go`
- **ParanoidxHandler** struct: Transport monitoring API for VPN1/VPN2/Tor
- **HandleStatus**: Reads protocol configs from data directory, checks active status
- **HandleLogs**: Reads log files from data/logs, supports limit parameter, no fake logs
- **HandleToggleProtocol**: Enables/disables transport protocols, validates protocol name

### `internal/api/bridge_chain.go`
- **BridgeChain**: Orchestrates VPN1→VPN2→Tor chain with health monitoring
- **BridgeManager**: Manages VPN1/VPN2 connections, config loading, health checks
- **VPNConfig**: Supports WireGuard, OpenVPN, Hysteria2, Xray protocols
- All methods: Start/Stop/StartVPN1/StopVPN1/StartVPN2/StopVPN2/CheckHealth/GetStatus

### `internal/auth/handlers.go`
- **AuthService**: Authentication/authorization with login, register, PIN, session lock, admin functions
- **HandleLogin**: Username/password auth, returns JWT tokens
- **HandleRegister**: Creates user with invite token, operator role
- **HandlePINSet/Verify/Change/Remove/Status**: Full PIN lifecycle
- **HandleSessionLock**: Locks session, requires PIN to unlock
- **Login**: Core auth logic with backoff, token generation, last login update
- **Admin methods**: CreateInvite, ListUsers, UpdateUser, DeleteUser, AuditLogs, SystemLogs, Stats

### `internal/api/log_aggregator.go`
- **LogAggregator**: Collects logs from app logs + system logs
- **GetLogs**: Retrieves, merges, sorts by timestamp, filters by source/level, pagination
- **readLogFile**: Reads and parses single log file
- **readSystemLogs**: Reads syslog/messages/auth.log, filters for ParanoidX entries
- **parseLogLine**: Supports RFC3339 and "2006/01/02 15:04:05 LEVEL [source] message" formats
- **HandleSystemLogs**: /api/admin/system-logs with limit/source/level query params

### `cmd/ParanoidX/main.go`
- Key initialization sections commented: config load, mainStore, authStore, authService, apiHandler, createAuthHandler

### `internal/config/config.go`
- **Config**: All node settings (listen, data dir, Tor, Bridge, Transport)
- **AuthConfig**: JWT secret, token TTLs, bcrypt cost, PIN length, rate limits
- **Load/Save**: JSON config with defaults

### `internal/api/rate_limit_middleware.go`
- **RateLimiter**: Per-IP sliding window rate limiting
- **Allow**: Checks request count per IP per interval
- **RateLimitMiddleware**: Creates HTTP middleware with excluded paths

### `internal/api/ws_auth.go`
- **WebSocketAuthMiddleware**: Token validation for WebSocket upgrades
- **UpgradeWithAuth**: Upgrades HTTP to WebSocket with token validation

## JavaScript Files Updated

### `dashboard/assets/js/dashboard.js`
- **UserDashboard**: Main controller for authenticated users
- **apiRequest**: Authenticated API requests with token injection, 401 handling
- **loadDashboard/renderSystemInfo/renderUserInfo**: Dashboard page
- **loadTransport/renderTransport/toggleProtocol**: Transport protocols page
- **loadLogs/renderLogs**: System logs page
- **startAutoRefresh**: 30-second periodic refresh
- **showToast**: Notifications (success/error/info/warning)

### `dashboard/assets/js/admin.js`
- **AdminDashboard**: Admin panel controller
- **loadInvites/renderInvites/createInvite/revokeInvite**: Invite management
- **loadUsers/renderUsers/updateUser/deleteUser**: User CRUD
- **loadAuditLogs/renderAuditLogs**: Audit log viewing
- **loadSystemLogs**: System logs from aggregator
- **loadStats/renderStats**: Statistics grid
- **showToast/renderPagination**: UI helpers

### `dashboard/assets/js/register.js`
- **Registration flow**: Invite token validation, username/password/confirm, redirect to login

## Dashboard HTML Files
- **login.html/register.html/pin-setup.html/unlock.html/transport.html**: All have proper form structure and JS integration

## Comment Style
- All comments in English
- Explain purpose, not just what code does
- Document parameters, return values, and side effects
- Note TODO/FIXME where real implementation needed