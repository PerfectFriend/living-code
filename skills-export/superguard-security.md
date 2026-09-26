--- name: superguard-security
category: security
trigger: Use when securing / auditing / evolving SuperGuard API, Dashboard, or actuator configurations. Covers JWT auth, WebSocket security, Fernet encryption, CORS, port management, and ox-alpha audit findings.
description: Class-level skill umbrella for SuperGuard security operations. Covers JWT auth, WebSocket security, Fernet encryption, CORS, port management, and ox-alpha audit findings.

# SuperGuard Security Operations

**Owner:** SuperGuard project
**Domain:** Security, authentication, encryption, audit
**Target ports:** 3000-3010 (API + Dashboard), PXNode (8080, 8000) — isolation

## Trigger
Use when securing / auditing / evolving SuperGuard API, Dashboard, or actuator configurations. Covers JWT auth, WebSocket security, Fernet encryption, CORS, port management, and ox-alpha audit findings.

## Preferences (user)
- Russian informal tone (братик), concise direct answers, no fluff
- Zero manual intervention — automated verification
- Reports to Telegram topic 252 (chat_id -1004431090317:252)
- Ports 3000-3010 for SuperGuard, 8080/8000 for PXNode — never overlap
- All secrets (bot tokens, encryption keys) stored in .env only, never in code
- Code should be auditable and testable
- **Color target filtering**: красные машины (HSV 0-10 ∪ 170-180, S≥80) — белые/серые блики отсекаются по насыщенности; цвет оценивается по ядру бокса (60%); морф-открытие убирает одиночные блики
- **Alarm audit**: первый (триггерный) кадр сохраняется в alarm_frames/; при отмене — restore в Telegram-сообщении; duration/resolved_by/resolve_type пишется в audit JSON
- **Telegram live-frame**: одно сообщение с progressive кадром (edit_message_media каждые N сек); при отмене → restored first frame + итоговый отчёт; кнопка ✅ Cancel Alarm в сообщении

## Preferences (user) — embedded style rules
- Respond in Russian informal (братик); keep it concise, no fluff
- Zero manual intervention — automated verification preferred
- All code/results should be auditable
- Reports delivered to Telegram topic 252

## PITFALLS (critical — capture here)
1. **HS256 fallback with default secret** — Never use `jwt_secret_key="change-me-in-production"` without RSA keys. Always generate `private.pem` + `public.pem` first, or raise RuntimeError.
2. **WebSocket without token validation** — `manager.connect(websocket, site_id)` must validate JWT from query params before accepting; close code 4401 on missing/invalid.
3. **Plaintext secrets in DB** — `local_key`, `device_id`, `ip` in actuator configs must be Fernet-encrypted with `SG_ENC_KEY` from .env. Never store in cleartext.
4. **Open registration without RBAC** — `/register` must require admin invite; add `require_role()` for mutations (actuators, cameras, rules).
5. **CORS misconfiguration** — Origins must match exactly: `http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:3001`, `http://127.0.0.1:3001`. Never 8080 in SuperGuard context.
6. **Port conflict with PXNode** — 8080 and 8000 are PXNode. SuperGuard must use 3000-3010 exclusively.
7. **Encryption key not persisted** — `SG_ENC_KEY` in .env must survive restarts. Generate once with `Fernet.generate_key()` and keep permanently.
8. **White/light-gray cars trigger false alarms** — старый ColorFilter считался по всей ROI, включая фары/стекла. Исправление: `MIN_SATURATION=80` + `CORE_FRACTION=0.6` (центральные 60% бокса) + морфологическое открытие 3×3. Белые машины (S<60) отсекаются. Результат: красная=1.0, белая=0.0, красная+блик=0.93.
9. **Full alarm audit lifecycle** — `alarm_metadata.audit` JSON fields: `triggered_at`, `trigger_source` (auto|manual|bot), `detections_summary`, `resolved_at`, `resolve_type` (auto|manual:<оператор>), `resolved_by`, `duration_sec`. При ручном отмене из Telegram: `resolve_type="manual:<username>"`, `resolved_by` = имя оператора.
10. **Single-message live-update alarm** — сообщение lives каждые `update_every` сек via `edit_message_media`. Хранится `first_frame` (кадр срабатывания). При отмене: `edit_message_media` с восстановлённым первым кадром + подписью: triggered_at, detections_summary, duration_sec, resolved_by, resolve_type.

## SKILLS (sub-tasks, loaded via skills/ directory)

### superguard-security/jwt
JWT token generation, validation, and RSA key management.

### superguard-security/websocket
WebSocket connection management with JWT authentication per site.

### superguard-security/actuator-encryption
Fernet encryption/decryption of actuator config fields (local_key, device_id, ip).

### superguard-security/cors
CORS origin management for SuperGuard API (ports 3000-3010).

### superguard-security/port-isolation
Port range isolation: 3000-3010 for SuperGuard, 8080/8000 for PXNode.

### superguard-security/telegram-bot
Telegram bot integration: message sending, notifier management, topic targeting, live-frame protocol, inline keyboard callbacks.

### superguard-security/audit
Code audit workflow: ox-alpha findings, phase plan, test generation.

### superguard-security/detection-engine
Target-color filtering + alarm audit protocol + live-frame Telegram protocol: ColorFilter (MIN_SATURATION, CORE_FRACTION, morphology), alarm_metadata.audit schema, live-frame protocol (first_frame, restore on cancel, duration/resolved_by in audit).

## REFERENCES (session-specific detail — add new .md files under references/)

### Existing references:
- `references/audit-oxalpha-20260822.md` — ox-alpha audit findings and phase plan
- `references/websocket-jwt-implementation.md` — JWT validation in WebSocket endpoint
- `references/fernet-encryption-setup.md` — SG_ENC_KEY generation and actuator config encryption
- `references/cors-port-configuration.md` — CORS origins and port conflict avoidance

### New references (this session):
- `references/sg-color-target-filtering.md` — Detailed ColorFilter logic: HSV ranges, MIN_SATURATION, CORE_FRACTION, morphology, test results (white=0.0, red=1.0, red+glare=0.93)
- `references/sg-alarm-audit-protocol.md` — Full alarm audit schema: all JSON fields, trigger/resolve lifecycle, duration calculation
- `references/sg-telegram-live-frame.md` — Live-frame protocol: single-message protocol, edit_media loop, first_frame restore, cancel flow with inline keyboard
- `references/sg-detection-engine-patches-20260824.md` — Summary of all detection_engine.py changes this session: ColorFilter, audit, Telegram live-frame, manual_cancel, manual_trigger

## SUPPORT FILES
- `scripts/verify-jwt-keys.py` — Verify RSA key pair consistency
- `scripts/verify-fernet.py` — Test Fernet encryption/decryption roundtrip
- `scripts/check-cors.py` — Validate CORS origins against running server
- `scripts/check-port-conflicts.py` — Verify no port overlap with PXNode
- `scripts/verify-color-filter.py` — Run HSV filter test: white frac=0.0, red frac=1.0, red+glare frac=0.93
- `scripts/verify-alarm-audit.py` — Validate alarm audit JSON schema has all required fields

## LAST AUDIT
2026-08-24: ColorFilter fix, alarm audit protocol, Telegram live-frame protocol — all implemented and tested. Fixes: white false alarms, full audit logging, live-frame Telegram messages with restore on cancel.