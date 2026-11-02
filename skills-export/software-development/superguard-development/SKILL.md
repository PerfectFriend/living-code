---
name: superguard-development
description: SuperGuard security platform development patterns.
category: software-development
---

# SuperGuard Development Patterns

## Overview
Patterns and techniques for developing the SuperGuard security platform - a FastAPI-based cross-platform security system with plugin architecture, WebSocket real-time updates, and multi-platform clients.

## Dependency Management
- Fix pyproject.toml formatting: Use `=` instead of `:` for per-file-ignores
- Resolve SQLAlchemy imports: Add missing `Table, Column` imports
- Handle reserved attribute names: Rename `metadata` fields to `media_metadata`
- Fix dependency conflicts: Downgrade problematic packages when needed
- Install missing packages: email-validator, aiosmtplib, aiomqtt

## Service Initialization
- Obtain contextual information (site_id) before initializing services
- Initialize dependent services in correct order
- Use proper session handling: `async with get_session_factory() as session:`
- Initialization sequence: database → event bus → plugin manager → services

## Plugin Development
### Actuator Plugins (inherit from `ActuatorPlugin`)
- Implement: `initialize()`, `turn_on()`, `turn_off()`, `toggle()`, `get_state()`, `test_connection()`, `shutdown()`
- Receive `PluginConfig` and `EventBus` in constructor
- Return `ActuatorState` objects

### Notifier Plugins (inherit from `NotifierPlugin`)
- Implement: `initialize()`, `send()`, `test()`, `shutdown()`
- Receive `PluginConfig` and `EventBus` in constructor
- Use `NotificationPayload` for message structure

## Dashboard Integration
- Mount static files: `app.mount("/dashboard", StaticFiles(directory=str(dashboard_path)), name="dashboard")`
- Create dashboard path: `dashboard_path = Path(__file__).parent.parent / "dashboard"`
- Ensure directory exists before mounting
- Serve media files separately

## Common Fixes
- bcrypt compatibility: Install bcrypt==4.0.1 for "__about__" attribute errors
- Redis dependency: Ensure redis-server running
- Port conflicts: Kill existing processes with `fuser -k 8000/tcp`
- WebSocket URL patterns: Use `/ws` prefix with site-specific endpoints

## Security Hardening (Phase 1 Critical Fixes)
- **WebSocket JWT Authentication**: Validate JWT token from query params before accepting connection (`websocket.py:44`). Close with code 4401 on missing/invalid token.
- **RSA Key Generation**: Generate RSA key pair on first run (`openssl genrsa -out private.pem 2048 && openssl rsa -in private.pem -pubout -out public.pem`). Remove HS256 fallback entirely.
- **Actuator Config Encryption**: Fernet (AES-128-CBC + HMAC) encryption for sensitive fields (local_key, device_id, ip, password). Key from `SG_ENC_KEY` env var.
- **Invite-Only Registration**: Registration requires valid invite token from admin. Tokens have max_uses, expiration, and role assignment.
- **RBAC System**: User roles (ADMIN, OPERATOR, VIEWER) via SiteUser table. Admin check requires superuser OR site admin role.
- **Audit Logging**: All user actions logged to audit_logs table (login, register, invite_create, invite_revoke, etc.). Visible only to admin via `/api/v1/auth/admin/audit`.
- **Admin User**: Default admin with username "admin", password from config, is_superuser=true.

## Alarm path wiring (verified in the follow-up audit)
- `detection_engine.py` raises the alarm, queues the actuator command
  (`actuator_engine.queue_command`) and sends Telegram directly.
- It does **not** call the DB notifier dispatcher. `notify.send_to_all` is
  invoked only from `camera_health.py` / `actuator_health.py`, i.e. on
  equipment loss. When adding a notifier channel, wire it into the alarm
  path too — a transport that only the health monitor can reach is not
  reachable from the event the product exists to report.
- Real transports live in `app/services/notify.py` (webhook via httpx, email
  via smtplib, pushover, mqtt, signal, sms via Twilio, telegram).

## Testing & Validation
- Initialize test data: admin user and test site
- Validate health endpoint: `GET /api/health`
- Check plugin availability via `/system/plugins`
- Test WebSocket connections with proper authentication
- Run the backend suite with `bash run_tests.sh` from `superguard-api/` —
  it loads `.env` without printing secrets; keep it that way.
- Build the dashboard with `npm run build` in `superguard-dashboard/`.
- The suite passing says nothing about the deployed unit: check
  `systemctl is-active superguard-node` separately.

## References
- `references/code-review-findings-2026-08.md` - 2026-08 multi-agent audit: SG_ENC_KEY fail-closed, RS256-only JWT, to_thread for OpenCV, honest-501 rule, hygiene checklist, open threads (track-ID matching, cooldown, tests)
- `references/superguard-auth-invite-rbac.md` - Invite-only registration, RBAC, audit logging patterns
- `references/superguard-actuator-encryption.md` - Fernet encryption for actuator config
- `references/superguard-websocket-jwt.md` - WebSocket JWT authentication patterns
- `references/superguard-jwt-rs256.md` - JWT RS256 asymmetric signing implementation
- `references/superguard-fernet-encryption.md` - Fernet encryption utility details
- `references/autonomous-evolution-phase1-patterns.md` - Phase 1 patterns (SSL, MediaMTX, Telegram, Dashboard)
- `references/superguard-development-error-transcripts.md` - Detailed error transcripts
- `references/monitor-tray-patterns.md` - System tray monitor patterns (pystray + AyatanaAppIndicator3)