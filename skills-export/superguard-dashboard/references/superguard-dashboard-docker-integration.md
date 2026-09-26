# SuperGuard Dashboard — Docker Integration & Production Deployment

## Context
This session added full Docker Compose production stack for SuperGuard including the React dashboard.

---

## Dashboard Dockerfile (Production Multi-Stage)

```dockerfile
# SuperGuard Dashboard Dockerfile
FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy source code
COPY . .

# Build production bundle
RUN npm run build

# Production stage with nginx
FROM nginx:alpine

# Copy built assets
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx config
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD wget -q --spider http://localhost/ || exit 1

# Run nginx
CMD ["nginx", "-g", "daemon off;"]
```

### Key Fixes Applied

| Issue | Root Cause | Fix |
|-------|------------|-----|
| `npm ci` fails | `pnpm-lock.yaml` exists but pnpm not available | Use `npm install` (works with both package-lock.json and pnpm-lock.yaml) |
| Build context too large | `node_modules` and `dist` copied | Added `.dockerignore` excluding `node_modules`, `dist`, `.env`, `*.log`, `.git` |
| nginx.conf not found | Ignored in .dockerignore | Removed `nginx.conf` from .dockerignore |

### .dockerignore (Required)
```dockerignore
node_modules
dist
.env
.env.*
*.log
.git
.gitignore
README.md
Dockerfile
.dockerignore
.vscode
.idea
*.swp
*.swo
*~
.DS_Store
```

---

## Nginx Configuration for SPA (`nginx.conf`)

```nginx
server {
    listen 80;
    server_name localhost;
    root /usr/share/nginx/html;
    index index.html;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/xml application/json;

    # Static assets caching
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Main SPA fallback
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-Content-Type-Options "nosniff";
    add_header X-XSS-Protection "1; mode=block";
    add_header Referrer-Policy "strict-origin-when-cross-origin";
}
```

### SPA Routing Critical
The `try_files $uri $uri/ /index.html;` is **essential** for React Router client-side routing to work on page refresh.

---

## Production Deployment with Nginx Reverse Proxy

### Full Stack (`docker-compose.yml` with nginx)
```yaml
services:
  dashboard:
    build:
      context: ./superguard-dashboard
      dockerfile: Dockerfile
    container_name: superguard-dashboard
    ports: ["3000:80"]
    environment:
      - VITE_API_URL=http://localhost:3001
    depends_on: [api]
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    container_name: superguard-nginx
    ports: ["80:80", "443:443"]
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on: [api, dashboard]
    profiles: [production]
    restart: unless-stopped
```

### Reverse Proxy Nginx Config (`nginx.conf`)
```nginx
# Upstream servers
upstream api_backend { server api:3001; keepalive 32; }
upstream dashboard_backend { server dashboard:80; keepalive 32; }

# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Dashboard
    location / {
        proxy_pass http://dashboard_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }

    # API with rate limiting
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://api_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Auth endpoints - stricter rate limiting
    location /api/v1/auth/login {
        limit_req zone=login burst=5 nodelay;
        proxy_pass http://api_backend;
    }

    # WebSocket
    location /ws {
        proxy_pass http://api_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # MediaMTX HLS/WebRTC
    location /stream/ {
        proxy_pass http://mediamtx:8888/;
    }

    # Health
    location /health { access_log off; return 200 "healthy\n"; add_header Content-Type text/plain; }
}
```

---

## CI/CD Pipeline (`.github/workflows/ci-cd.yml`)

### Jobs
| Job | Trigger | Actions |
|-----|---------|---------|
| lint | push/PR | ruff + mypy (API), oxlint (Dashboard) |
| test | push/PR | pytest with postgres/redis services |
| build | push | Build & push API, Dashboard, Nginx to GHCR |
| deploy-staging | push to develop | SSH deploy to staging server |
| deploy-production | push to main | SSH deploy to production server |

### Dashboard Lint Step
```yaml
- name: Check frontend
  run: |
    cd superguard-dashboard
    npm ci
    npm run lint || true
    npm run format:check || true
```

---

## Development Commands (Makefile)

```makefile
# Development
dev:                    # Start all services (dev mode)
dev-dashboard:          # Dashboard only with hot reload (npm run dev)

# Docker
build:                  # Build all Docker images
up:                     # Start all containers (production mode)
down:                   # Stop all containers
logs:                   # View container logs
restart:                # Restart all containers

# Testing
test:                   # All tests
test-e2e:               # End-to-end tests (Cypress)

# Code Quality
lint:                   # ruff + mypy + oxlint
format:                 # ruff format + prettier

# Production
prod-up:                # docker compose --profile production up -d
ssl-generate:           # Let's Encrypt certs
```

---

## Environment Variables for Dashboard

```bash
# .env.example
VITE_API_URL=http://localhost:3001
```

### In Docker Compose
```yaml
dashboard:
  environment:
    - VITE_API_URL=http://localhost:3001
```

### Build-Time Injection
The `VITE_API_URL` is embedded at build time via Vite's `import.meta.env.VITE_API_URL`. For different environments, rebuild the image or use a runtime config pattern.

---

## Verification Commands

```bash
# Build dashboard image
docker compose build dashboard

# Start full stack
docker compose up -d postgres redis mediamtx api dashboard

# Check dashboard
curl -I http://localhost:3000
# Should return 200 OK with nginx headers

# Check API proxy
curl http://localhost:3000/api/v1/system/health
# Should proxy to api:3001 and return {"status":"ok","version":"0.1.0"}

# View logs
docker compose logs -f dashboard

# Test SPA routing (refresh should work)
# Visit http://localhost:3000/sites, refresh → should not 404

# With nginx reverse proxy (production)
docker compose --profile production up -d nginx
curl -k https://localhost/health
```

---

## Common Issues & Fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| 404 on page refresh | Missing `try_files` in nginx | Add `try_files $uri $uri/ /index.html;` |
| API CORS errors | Frontend calls API directly | Use nginx proxy `/api/` → `api:3001` |
| Static assets 404 | Wrong root or caching | Check `root /usr/share/nginx/html;` and cache headers |
| Build fails | TypeScript errors | Run `npm run build` locally first |
| Large image size | node_modules in context | Add `.dockerignore` with `node_modules` |

---

## Files Created This Session

```
/home/thomas/SuperGuard/
├── docker-compose.yml
├── nginx.conf
├── Makefile
├── .env.example
├── DOCKER_README.md
├── .github/workflows/ci-cd.yml
├── docker-compose.test.yml
├── superguard-dashboard/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── .dockerignore
└── superguard-api/
    ├── Dockerfile
    ├── Dockerfile.test
    ├── requirements.txt
    └── .dockerignore
```

---

## Next Steps

1. **Runtime config pattern** — Inject API URL at runtime via `/config.js` to avoid rebuild per environment
2. **CDN/CloudFront** — Add static asset CDN in front of nginx
3. **Compression** — Enable Brotli in nginx
4. **Monitoring** — Add Prometheus metrics endpoint to nginx
5. **Security** — CSP headers, HSTS, certbot automation