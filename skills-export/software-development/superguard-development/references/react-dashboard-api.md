# React Dashboard API Configuration

## Overview
The React/TypeScript dashboard (web-dashboard/) communicates with FastAPI backend. Critical configuration points:

## API Base URL
```typescript
// src/api.ts - MUST match FastAPI port
const API_BASE = 'http://127.0.0.1:8080';  // NOT 8000!
```

## CORS Configuration (.env)
```ini
CORS_ORIGINS=["http://localhost:5173", "http://localhost:8080", "https://dashboard.stmaria.org"]
```

## Vite Proxy (Alternative to CORS)
```typescript
// vite.config.ts
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true,
      },
    },
  },
})
```

## Auth Flow
1. Login POST `/api/v1/auth/login` → access_token + refresh_token
2. Store tokens in localStorage
3. All requests include `Authorization: Bearer <access_token>`
4. 401 → auto-refresh via `/api/v1/auth/refresh`
5. Refresh fails → clear tokens, redirect to /login

## Common Issues
- **401 on all requests** - API_BASE wrong port, or CORS blocked
- **Login works but /me fails** - Token created with RS256 but validated with HS256 (check key paths)
- **CORS errors** - FastAPI .env CORS_ORIGINS missing dashboard origin

## Build/Dev
```bash
npm run dev      # Dev server on :5173
npm run build    # Production build to dist/
npm run preview  # Preview production build
```