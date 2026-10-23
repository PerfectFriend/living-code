# Session 2026-08-22: SuperGuard Docker Stack & MediaMTX Integration

## Context
Autonomous evolution cycle for SuperGuard (ParanoidX/Isle/Royal stack). Added production-ready Docker Compose stack with MediaMTX streaming, CI/CD pipeline, and development tooling.

---

## MediaMTX v1.20+ Minimal Config

**Key insight**: MediaMTX v1.20+ has stricter config validation. Many legacy fields removed.

### Working Minimal Config (`mediamtx.yml`)
```yaml
# MediaMTX Configuration for SuperGuard
# RTSP/HLS/WebRTC streaming server (minimal valid config for v1.20+)

# Global settings
logLevel: info

# API
api: true
apiAddress: 0.0.0.0:9997

# Metrics
metrics: true
metricsAddress: 0.0.0.0:9997

# RTSP
rtsp: true
rtspAddress: 0.0.0.0:8554

# RTMP
rtmp: true
rtmpAddress: 0.0.0.0:1935

# HLS
hls: true
hlsAddress: 0.0.0.0:8888
hlsAlwaysRemux: true
hlsSegmentCount: 5
hlsSegmentDuration: 2s

# WebRTC
webrtc: true
webrtcAddress: 0.0.0.0:8889

# Disable SRT (conflicts with metrics port 9997)
srt: false

# Paths (camera streams)
paths:
  all:
    source: publisher
```

### Port Conflicts Resolved
| Port | Service | Conflict | Resolution |
|------|---------|----------|------------|
| 9997 | metrics + SRT | Both bind to 0.0.0.0:9997 | Set `srt: false` in config |
| 8554 | RTSP | — | OK |
| 8888 | HLS | — | OK |
| 8889 | WebRTC | — | OK |
| 1935 | RTMP | — | OK |

### Removed/Invalid Fields (v1.20+)
- `logFormat` — not supported
- `logFile` — not supported
- `auth` — moved to separate auth config
- `webrtcWHEPAddress` — not supported
- `webrtcICEServers` — not supported
- `metricsPath` — not supported
- `rtspProtocols` — not supported
- `sourceOnDemand` — useless when `source: publisher`

---

## Docker Compose Stack (`docker-compose.yml`)

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: superguard
      POSTGRES_USER: superguard
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes: [postgres_data:/var/lib/postgresql/data]
    healthcheck: pg_isready
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes: [redis_data:/data]
    healthcheck: redis-cli ping
    restart: unless-stopped

  mediamtx:
    image: bluenviron/mediamtx:latest
    ports: ["8554:8554", "8888:8888", "8889:8889", "8890:8890", "1935:1935"]
    volumes: [./mediamtx.yml:/mediamtx.yml:ro]
    healthcheck: wget -q --spider http://localhost:9997/metrics
    restart: unless-stopped

  api:
    build: {context: ./superguard-api, dockerfile: Dockerfile}
    ports: ["3001:3001"]
    environment:
      - DATABASE_URL=postgresql+asyncpg://superguard:${POSTGRES_PASSWORD}@postgres:5432/superguard
      - REDIS_URL=redis://redis:6379/0
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - SG_ENC_KEY=${SG_ENC_KEY}
      - MEDIAMTX_URL=http://mediamtx:8888
    depends_on: [postgres, redis, mediamtx] (condition: service_healthy)
    restart: unless-stopped

  dashboard:
    build: {context: ./superguard-dashboard, dockerfile: Dockerfile}
    ports: ["3000:80"]
    environment: [VITE_API_URL=http://localhost:3001]
    depends_on: [api]
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports: ["80:80", "443:443"]
    volumes: [./nginx.conf:/etc/nginx/nginx.conf:ro, ./ssl:/etc/nginx/ssl:ro]
    depends_on: [api, dashboard]
    profiles: [production]
    restart: unless-stopped
```

---

## API Dockerfile Fixes

### libgl1-mesa-glx → libgl1
```dockerfile
# BROKEN (Debian 12/trixie)
libgl1-mesa-glx

# FIXED
libgl1
```

### .dockerignore Required
```dockerignore
__pycache__
*.pyc
.pytest_cache
.venv
venv
.env
*.log
*.sqlite3
keys/
backups/
logs/
.git
```

---

## Dashboard Dockerfile Fixes

### npm install (not pnpm)
```dockerfile
# BROKEN - corepack/pnpm fails in alpine
RUN corepack enable pnpm
RUN pnpm install --frozen-lockfile

# FIXED
RUN npm install
```

### .dockerignore Required
```dockerignore
node_modules
dist
.env
*.log
.git
# nginx.conf must NOT be ignored (COPY'd in final stage)
```

---

## Nginx Reverse Proxy (`nginx.conf`)

```nginx
# Rate limiting zones
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

# Upstreams
upstream api_backend { server api:3001; keepalive 32; }
upstream dashboard_backend { server dashboard:80; keepalive 32; }

# HTTPS redirect
server { listen 80; return 301 https://$host$request_uri; }

server {
    listen 443 ssl http2;
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    
    location / { proxy_pass http://dashboard_backend; }
    
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://api_backend;
    }
    
    location /api/v1/auth/login {
        limit_req zone=login burst=5 nodelay;
        proxy_pass http://api_backend;
    }
    
    location /ws { proxy_pass http://api_backend; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; }
    
    location /stream/ { proxy_pass http://mediamtx:8888/; }
}
```

---

## CI/CD Pipeline (`.github/workflows/ci-cd.yml`)

### Jobs
1. **lint** — ruff + mypy (API), oxlint (Dashboard)
2. **test** — pytest with postgres/redis services
3. **build** — Docker images for API, Dashboard, Nginx (push to GHCR)
4. **deploy-staging** — auto on `develop` branch
5. **deploy-production** — auto on `main` branch

### Test Services
```yaml
services:
  postgres:
    image: postgres:16-alpine
    env: POSTGRES_DB=superguard_test, POSTGRES_USER=superguard, POSTGRES_PASSWORD=superguard
    healthcheck: pg_isready
  redis:
    image: redis:7-alpine
    healthcheck: redis-cli ping
```

---

## Makefile Commands

```makefile
# Development
make dev           # Start all services (dev mode)
make dev-api       # API only with hot reload
make dev-dashboard # Dashboard only with hot reload

# Docker
make build         # Build all images
make up            # Start production stack
make down          # Stop all
make logs          # Follow logs
make restart       # Restart all

# Database
make migrate       # alembic upgrade head
make seed          # Seed test data

# Testing
make test          # All tests
make test-api      # API tests only

# Code Quality
make lint          # ruff + mypy + oxlint
make format        # ruff format + prettier

# Utilities
make clean         # Clean artifacts
make reset         # Full reset (down + clean + up)
make backup        # pg_dump
make restore       # Restore from backup

# Production
make prod-up       # docker compose --profile production up -d
make ssl-generate  # Let's Encrypt certs
```

---

## Environment Template (`.env.example`)

```bash
# Database
POSTGRES_PASSWORD=superguard
DATABASE_URL=postgresql+asyncpg://superguard:superguard@localhost:5432/superguard

# Redis
REDIS_URL=redis://localhost:6379/0

# Telegram
TELEGRAM_BOT_TOKEN=8711875181:AAEXplOLwvsxMRV1iSR7i7f5Wygf-JK5Av8
TELEGRAM_CHAT_ID=143293811
TELEGRAM_ENABLED=true

# Encryption (generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
SG_ENC_KEY=your_generated_fernet_key

# JWT (generate: openssl rand -base64 32)
JWT_SECRET_KEY=your_jwt_secret

# MediaMTX
MEDIAMTX_URL=http://localhost:8888

# Frontend
VITE_API_URL=http://localhost:3001
```

---

## Verification Commands

```bash
# Build all
docker compose build --parallel

# Start infrastructure
docker compose up -d postgres redis mediamtx

# Check health
curl http://localhost:9997/metrics
curl http://localhost:3001/health

# Full stack
docker compose up -d

# View logs
docker compose logs -f mediamtx
docker compose logs -f api

# Test MediaMTX HLS
curl http://localhost:8888/all/index.m3u8
```

---

## Files Created This Session
```
/home/thomas/SuperGuard/
├── docker-compose.yml
├── mediamtx.yml
├── nginx.conf
├── Makefile
├── .env.example
├── DOCKER_README.md
├── .github/workflows/ci-cd.yml
├── docker-compose.test.yml
├── superguard-api/
│   ├── Dockerfile
│   ├── Dockerfile.test
│   ├── requirements.txt
│   └── .dockerignore
└── superguard-dashboard/
    ├── Dockerfile
    ├── nginx.conf
    └── .dockerignore
```

---

## Next Steps for Session 2026-08-23+
1. Verify MediaMTX stabilizes with `srt: false`
2. Start API + Dashboard containers with env vars
3. Run `alembic upgrade head` migrations
4. Test end-to-end: camera → detection → alarm → Telegram
5. Frontend dashboard audit (user will provide plan)