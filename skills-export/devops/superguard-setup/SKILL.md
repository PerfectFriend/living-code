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
- PostgreSQL and Redis running
- Telegram bot token and chat ID configured in `.env`

## Setup Steps

1. **Clone repository** (if not already):
   ```bash
   git clone <repo-url> /home/thomas/SuperGuard
   cd /home/thomas/SuperGuard
   ```

2. **Backend API**:
   - Create virtual environment: `python -m venv .venv`
   - Activate: `source .venv/bin/activate`
   - Install dependencies: `pip install -r requirements.txt`
   - Set environment variables in `.env` (see `app/core/config.py` for required keys)
   - Run migrations (if any) – currently using SQLite; ensure `superguard.db` exists.
   - Start API: `uvicorn app.main:app --host 127.0.0.1 --port 3001`

3. **Dashboard**:
   - `cd superguard-dashboard`
   - Install: `npm install`
   - Set `VITE_API_URL=http://localhost:3001/api/v1` in `.env`
   - Start dev server: `npm run dev` (or `npm run build` for production)

4. **Login Page Customization**:
   - Edit `src/pages/Login.tsx`:
     - Set background image via `<img id="bg-img" src="/onboarding-bg.jpg" ...>`.
     - Add grey overlay: `<div style={{position:'absolute',top:0,left:0,width:'100%',height:'100%',backgroundColor:'rgba(0,0,0,0.5)'}}></div>`.
     - Title is set in `public/index.html` (`<title>Super Guardian AI</title>`).
     - Subtitle (if needed) can be added as a separate element; currently not present – add if required.

5. **Telegram Bot**:
   - Ensure only one instance runs. Check with `ps aux | grep telegram` and kill duplicates.
   - The bot is started automatically by the API lifespan; avoid manual runs.

6. **Logs**:
   - Detection logs: `logs/detection.log` (can be cleared with `> logs/detection.log`).
   - API logs: stdout of uvicorn.
   - Dashboard logs: npm/dev console.

## Common Pitfalls

- **Telegram bot conflict**: Error `telegram.error.Conflict: Conflict: terminated by other getUpdates request` indicates another bot instance using the same token. Kill all processes using the token before starting API.
- **Password verification fails**: Ensure `app/core/security.py` includes `bcrypt` scheme in `CryptContext`. If using `pbkdf2_sha512` only, hashes generated with bcrypt will not verify.
- **Login page shows old styling**: Verify changes to `Login.tsx` and `index.html`; restart dashboard dev server after changes.
- **Port 3001 already in use**: Use `lsof -ti:3001 | xargs kill -9` to free the port.

## Verification

- API health: `curl http://127.0.0.1:3001/api/v1/system/health`
- Login page: visit `http://localhost:3000/login` and verify title/subtitle and grey overlay.
- Detection: ensure camera feeds are processing and alarms trigger as expected.

## References

- See `references/login-page-customization.md` for detailed CSS/JS adjustments.
- See `references/telegram-bot-conflict.md` for steps to resolve bot duplication.
- See `references/password-verification-fix.md` for fixing login password verification.