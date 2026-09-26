# Auth Middleware Trap - Login Page Served Instead of Dashboard

## The Problem
Backend auth middleware serves the login page HTML (with inline CSS for transparent fields, background image) instead of the dashboard HTML when:
- Token is missing/expired
- Cookie not sent with request
- Route not properly excluded from auth middleware

## What Happened
The `/dashboard/` route was being served as the login page because:
1. The auth middleware (`OptionalAuth` or similar) checks for valid token
2. If no valid token, it renders `login.html` instead of passing through
3. The cookie was being set but NOT sent with subsequent requests

## Root Cause
```go
// In main.go - auth middleware wraps dashboard handler
func createAuthHandler(h http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        // If token invalid/missing, serves login page instead of 401
        if !validToken(r) {
            renderLoginPage(w)  // WRONG - should return 401 or redirect
            return
        }
        h.ServeHTTP(w, r)
    })
}
```

## The Fix
1. **Cookie must be sent**: `credentials: 'same-origin'` in all fetch calls
2. **Route exclusion**: Dashboard route must be excluded from auth middleware or handle 401 properly
3. **Verify served HTML**: Check that `/dashboard/` returns dashboard HTML (10093 bytes, 16 data-page attrs), NOT login page HTML (12528 bytes, inline CSS for transparent fields)

## Detection
```python
# Check served HTML is dashboard, not login
req = Request("http://localhost:8000/dashboard/", headers={"Cookie": cookie})
html = urlopen(req).read().decode()

# Dashboard indicators
assert 'data-page="dashboard"' in html
assert 'data-page="transport"' in html
assert len(re.findall(r'data-page="([^"]+)"', html)) == 16

# Login page indicators (BAD)
assert 'onboarding-center.jpg' not in html
assert 'map-field' not in html
assert 'Courier New' not in html  # Only in login page
```

## Prevention
- Always verify served HTML matches expected page
- Test with real browser + F12 Console
- Check `credentials: 'same-origin'` in all fetch calls
- Ensure auth middleware returns 401 for API routes, not HTML