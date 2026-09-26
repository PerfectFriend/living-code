# SuperGuard Dashboard API URL Configuration

## Runtime Setup

Create `.env` in the dashboard directory:

```
VITE_API_URL=http://localhost:8080/api/v1
```

Build with the env var set:

```bash
cd /home/thomas/SuperGuard/superguard-dashboard
VITE_API_URL=http://localhost:8080/api/v1 npm run build
```

The built dist will hardcode `http://localhost:8080/api/v1` as the axios `baseURL`.

## Verification

**API health:**
```bash
curl http://localhost:8080/health
# {"status":"ok","version":"0.1.0"}
```

**Login test:**
```bash
curl -s -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"admin123"}'
# {"access_token":"...","refresh_token":"...","token_type":"bearer","expires_in":900}
```

## CORS

The API must return these headers for `http://localhost:3000`:
- `access-control-allow-credentials: true`
- `access-control-allow-origin: http://localhost:3000`

If the user says "this is not a cache problem" — believe them. Do not suggest clearing cache as a first resort.

## Common Issues

- Missing `.env` → frontend uses default URL
- Wrong `VITE_API_URL` → rebuild dist
- API server not running → start uvicorn
- CORS misconfigured → API must allow localhost:3000

## Notes from Session

User explicitly stated: "if I say something is not working, it's NEVER a cached page problem." Always take user at face value when they assert this. If login fails with Network Error and user denies it's cache, check:
1. `.env` file exists and has correct value
2. Dist was rebuilt with `VITE_API_URL` set
3. API server is running on port 8080
4. CORS headers present on login response