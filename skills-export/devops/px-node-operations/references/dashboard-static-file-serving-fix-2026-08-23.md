# Dashboard Static File Serving Fix — 2026-08-23

## Problem
Dashboard pages (`/`, `/dashboard`, `/dashboard/`) were not serving `dashboard.html` with sidebar. Instead:
- `/dashboard/` returned directory listing (404 on assets)
- `/dashboard` returned directory listing
- Root `/` worked only because it had a special handler

## Root Cause
In `cmd/ParanoidX/main.go`, the `createAuthHandler()` function had a handler:
```go
mux.Handle("/dashboard/", authService.RequireAuth(http.StripPrefix("/dashboard/", dashboardFS)))
```
This intercepted `/dashboard/` and `/dashboard` **before** the root handler could serve `dashboard.html` for authenticated users.

The root handler (`r.URL.Path == "/" || r.URL.Path == "/dashboard" || r.URL.Path == "/dashboard/"`) was never reached for `/dashboard/` because the FileServer handler matched first.

## Fix Applied
Removed the protected `/dashboard/` FileServer handler from `createAuthHandler()`. The root handler now serves `dashboard.html` for all three routes (`/`, `/dashboard`, `/dashboard/`) when user is authenticated.

## Files Modified
- `cmd/ParanoidX/main.go` — Removed duplicate `dashboardFS` declaration and protected `/dashboard/` handler

## Verification
```bash
# All three routes serve dashboard with sidebar
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/         # 200, sidebar=true
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/dashboard    # 200, sidebar=true
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/dashboard/   # 200, sidebar=true

# Static assets served correctly
curl http://localhost:8080/dashboard/assets/css/main.css   # 200
curl http://localhost:8080/dashboard/assets/js/dashboard.js # 200
```

## Pitfall
If you add any `mux.Handle("/dashboard/", ...)` in `createAuthHandler()`, it WILL intercept the routes again. All dashboard routes must be handled by the root handler in the authenticated path.