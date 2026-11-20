# Docker-Free Dashboard + API Deployment — 2026-08-23

## Context
User demanded removal of Docker for dashboard and API development. Only PostgreSQL, Redis, MediaMTX remain in Docker.

## Dashboard (React + Vite) — Local Serve

### Build
```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
# Output: dist/ with index.html, assets/, onboarding-bg.jpg
```

### Serve Static Files
```bash
# Production-like static serve
npx serve -s dist -l 3000

# Or development with HMR (if needed)
npm run dev  # Runs on :5173, proxies API to :3001
```

### Background Process Management
```bash
# Start dashboard in background
nohup npx serve -s dist -l 3000 > dashboard.log 2>&1 &

# Or use process manager (pm2, systemd, etc.)
pm2 start npx --name superguard-dashboard -- serve -s dist -l 3000
```

## API (FastAPI + Python) — Local Run

### Install Dependencies
```bash
cd /home/thomas/SuperGuard/superguard-api
pip install --break-system-packages -r requirements.txt
```

### Run Server
```bash
# Development with reload
uvicorn app.main:app --host 0.0.0.0 --port 3001 --reload

# Production
uvicorn app.main:app --host 0.0.0.0 --port 3001 --workers 4
```

### Background Process
```bash
nohup uvicorn app.main:app --host 0.0.0.0 --port 3001 > api.log 2>&1 &
```

## Infrastructure (Keep in Docker)
```yaml
# docker-compose.yml - only these services
services:
  postgres:
    image: postgres:16-alpine
    ports: ["5432:5432"]
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
  mediamtx:
    image: bluenviron/mediamtx:latest
    ports: ["8554:8554", "8888:8888", "8889:8889", "8890:8890", "1935:1935"]
```

```bash
cd /home/thomas/SuperGuard && docker compose up -d postgres redis mediamtx
```

## Verification
```bash
# Dashboard
curl http://localhost:3000/

# API
curl http://localhost:3001/api/v1/auth/login -X POST -H "Content-Type: application/json" -d '{"username":"admin","password":"BabaYaga#878"}'

# Full flow test
TOKEN=$(curl -s -X POST http://localhost:3001/api/v1/auth/login -H "Content-Type: application/json" -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)
curl -H "Authorization: Bearer $TOKEN" http://localhost:3000/dashboard
```

## Pitfalls
- **Static file paths**: `onboarding-bg.jpg` must be in `dist/` (copy from `public/` during build or add to `vite.config.ts` publicDir)
- **API URL**: Dashboard build uses `VITE_API_URL=http://localhost:3001/api/v1` — ensure `.env` or build env var set
- **CORS**: API must allow `http://localhost:3000` origin (configured in FastAPI `CORSMiddleware`)
- **Port conflicts**: Kill existing processes on 3000/3001 before starting
- **PostgreSQL connection**: API connects to `localhost:5432` (Docker publishes to host)
- **Process persistence**: Use `nohup`, `pm2`, or systemd for background survival across terminal closes

## SuperGuard Port 3000 Configuration (Post-Cleanup 2026)
- **Frontend (Vite preview)**: `npx vite preview --host 0.0.0.0 --port 3000` — serves the SuperGuard dashboard in development; after AI model cleanup (removing `/home/thomas/models/`, `/home/thomas/.ollama/`, `/home/thomas/build/llama.cpp*`), no legacy processes occupy port 3000
- **Backend API**: `PORT=4000` default (from `~/Projects/superguardGAIS/.env`); override with `PORT=3000` via `SG_PORT=3000` environment variable for integrated dashboard+API deployment
- **Verification**: After removing AI models, confirm port 3000 is free: `cat /proc/net/tcp | awk '{print $2}' | while read addr; do port=$((16#${addr##*:})); [ "$port" = "3000"] && echo "Port 3000 in use: $addr"; done` returns nothing when clean
- **CORS coordination**: Ensure FastAPI `CORSMiddleware` allows `http://localhost:3000` and `http://127.0.0.1:3000` origins when running dashboard + API together


## Script Template: `scripts/start-local.sh`
```bash
#!/bin/bash
set -e

echo "Starting SuperGuard stack (Docker-free)..."

# 1. Infrastructure
cd /home/thomas/SuperGuard
docker compose up -d postgres redis mediamtx

# 2. Dashboard
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
nohup npx serve -s dist -l 3000 > /tmp/dashboard.log 2>&1 &
echo "Dashboard PID: $!"

# 3. API
cd /home/thomas/SuperGuard/superguard-api
nohup uvicorn app.main:app --host 0.0.0.0 --port 3001 > /tmp/api.log 2>&1 &
echo "API PID: $!"

echo "Stack ready: Dashboard http://localhost:3000, API http://localhost:3001"
```

## Stop All
```bash
pkill -f "npx serve"
pkill -f "uvicorn app.main:app"
cd /home/thomas/SuperGuard && docker compose down
```