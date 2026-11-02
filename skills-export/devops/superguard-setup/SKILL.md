---
name: superguard-setup
description: Setup and troubleshoot SuperGuard AI Alarm System.
version: 1.0.0
author: Hermes Agent
license: MIT
category: devops
tags: [superguard, setup, troubleshooting]
related_skills: []
---

# SuperGuard AI Alarm System Setup

## When to Use
Use this skill when setting up a new SuperGuard instance, troubleshooting login/API issues, customizing the login page (title, subtitle, background overlay), resolving Telegram bot conflicts, verifying system health, or fixing password verification.

This skill covers common tasks for deploying and maintaining the SuperGuard system:
- API backend (FastAPI, Uvicorn, PostgreSQL, Redis)
- Dashboard (React/Vite)
- Login page customization
- Telegram bot integration
- Log management

## Prerequisites

- Python 3.11+ with virtual environment
- Node.js >=18 for dashboard
- Telegram bot token and chat ID configured in `.env`
- Database: SQLite by default (`superguard-api/superguard.db`), or PostgreSQL when
  `DATABASE_URL=postgresql+asyncpg://…` is set. The compose stack ships
  `postgres:16`; both paths are live — do not assume SQLite-only.
- Redis for the event bus / WebSocket fan-out

## Where things live

- Repo: `/home/thomas/Projects/SuperGuard` (branch `stable-working`). The old
  `/home/thomas/SuperGuard` path appears in README and DOCS_RU and is wrong —
  scripts that hardcode it fail immediately.
- API: `superguard-api/` — package `app/`, tests in `superguard-api/tests/`
- Dashboard: `superguard-dashboard/` (NOT `web-dashboard/`)
- Legacy package `superguard/` at the repo root is dead code — the new API
  imports nothing from it. Do not wire new work through it.

## Setup Steps

1. **Clone repository** (if not already):
   ```bash
   git clone <repo-url> /home/thomas/Projects/SuperGuard
   cd /home/thomas/Projects/SuperGuard
   ```

2. **Backend API**:
   - Create virtual environment: `python -m venv .venv`
   - Activate: `source .venv/bin/activate`
   - Install dependencies: `pip install -r superguard-api/requirements.txt`
   - Set environment variables in `superguard-api/.env` (see `app/core/config.py`
     for required keys). `HOST=0.0.0.0` binds the API to the LAN — use
     `127.0.0.1` unless remote access is intended.
   - Run migrations: `alembic upgrade head` from `superguard-api/`
   - Start API: `uvicorn app.main:app --host 127.0.0.1 --port 8000`
     (or `bash superguard-api/run_api.sh`)

3. **Dashboard**:
   - `cd superguard-dashboard`
   - Install: `npm install`
   - Set `VITE_API_URL=http://localhost:8000/api/v1` in `.env`
   - Start dev server: `npm run dev` (or `npm run build` for production)

4. **Node service (the deployed unit)**:
   - `deploy/superguard-node.service` runs the API as `User=superguard`,
     `Type=notify`, with `ExecStartPre` pointing at `deploy/preflight.sh`.
   - **The `.env` must be owned by the service account and mode 0600.** The
     preflight refuses to start when the unit's user cannot read it
     (exit 78 / `status=78/CONFIG`), and the unit then enters a restart loop
     with `NRestarts` climbing. Fix ownership, not the mode:
     `chown superguard:superguard superguard-api/.env && chmod 600 superguard-api/.env`.
   - Install helpers: `deploy/install_node.sh`, `deploy/preflight.sh`,
     `deploy/superguard_node.py` (has a `--check` preflight mode).

5. **Login Page Customization**:
   - Edit `src/pages/Login.tsx`:
     - Set background image via `<img id="bg-img" src="/onboarding-bg.jpg" ...>`.
     - Add grey overlay: `<div style={{position:'absolute',top:0,left:0,width:'100%',height:'100%',backgroundColor:'rgba(0,0,0,0.5)'}}></div>`.
     - Title is set in `public/index.html` (`<title>Super Guardian AI</title>`).
     - Subtitle (if needed) can be added as a separate element; currently not present – add if required.

6. **Telegram Bot**:
   - Ensure only one instance runs. Check with `ps aux | grep telegram` and kill duplicates.
   - The bot is started automatically by the API lifespan; avoid manual runs.

7. **Logs**:
   - Detection logs: `superguard-api/logs/detection.log` (can be cleared with
     `> superguard-api/logs/detection.log`).
   - API logs: stdout of uvicorn.
   - Dashboard logs: npm/dev console.

## Common Pitfalls

- **Telegram bot conflict**: Error `telegram.error.Conflict: Conflict: terminated by other getUpdates request` indicates another bot instance using the same token. Kill all processes using the token before starting API.
- **Password verification fails**: Ensure `app/core/security.py` includes `bcrypt` scheme in `CryptContext`. If using `pbkdf2_sha512` only, hashes generated with bcrypt will not verify.
- **Login page shows old styling**: Verify changes to `Login.tsx` and `index.html`; restart dashboard dev server after changes.
- **Port 8000 already in use**: Use `lsof -ti:8000 | xargs kill -9` to free the port.
- **Node unit restarts in a loop with exit 78**: The unit user cannot read
  `superguard-api/.env`. Check `ls -l superguard-api/.env` — it must be owned
  by `superguard`, not by your login account, and still 0600.
- **Frontend calls a port nothing listens on**: the dashboard hardcodes
  `http://localhost:8080` in some pages while the API is on 8000. Read the
  port out of `VITE_API_URL` / `config.py` instead of trusting the literal.
- **A "live" log file that proves nothing**: `logs/detection.log` can contain
  only test output (`httpx http://test/…`). Check the writer before claiming
  the service is running.
- **The service may not be running at all**: `systemctl is-active superguard-node`
  and `ps aux | grep -i superguard` are the ground truth; a green test suite
  says nothing about the deployed unit.

## Verification

- API health: `curl http://127.0.0.1:8000/api/v1/system/health`
- Backend suite: `cd superguard-api && bash run_tests.sh` (the script loads
  `.env` without printing secrets — keep it that way)
- Dashboard build: `cd superguard-dashboard && npm run build`
- Deployed unit: `systemctl is-active superguard-node` → must be `active`,
  not `failed` with a rising restart counter
- Login page: visit `http://localhost:5173/login` and verify title/subtitle and grey overlay.
- Detection: ensure camera feeds are processing and alarms trigger as expected.

## References

- See `references/login-page-customization.md` for detailed CSS/JS adjustments.
- See `references/telegram-bot-conflict.md` for steps to resolve bot duplication.
- See `references/password-verification-fix.md` for fixing login password verification.