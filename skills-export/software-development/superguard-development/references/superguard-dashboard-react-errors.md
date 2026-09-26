# SuperGuard Dashboard - React/Vite Error Transcripts and Solutions

This document contains React/Vite dashboard-specific errors encountered during development and their solutions.

## Error 1: Duplicate BrowserRouter - Nested Router Error
**Error:** `Uncaught Error: You cannot render a <Router> inside another <Router>. You should never have more than one in your app.`
**Context:** Dashboard React app with `main.tsx` wrapping `App` in `<BrowserRouter>` AND `App.tsx` also wrapping content in `<BrowserRouter>`
**Root Cause:** Both entry point and App component created their own BrowserRouter
**Solution:** Remove BrowserRouter from App.tsx, keep only in main.tsx:

```tsx
// main.tsx - KEEP this as the single BrowserRouter provider
import { BrowserRouter } from 'react-router-dom';
import App from './App';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>,
);

// App.tsx - REMOVE BrowserRouter, use only Routes/Route/NavLink
import { Routes, Route, NavLink } from 'react-router-dom'; // No BrowserRouter!

function App() {
  return (
    <div className="app">
      <Routes>
        <Route path="/" element={<HomePage />} />
        {/* ... other routes */}
      </Routes>
    </div>
  );
}
```

## Error 2: BrowserRouter Import Alias Mismatch
**Error:** `Uncaught ReferenceError: BrowserRouter is not defined`
**Context:** In `App.tsx`, imported as `BrowserRouter as Router` but used as `<BrowserRouter>` in JSX
```tsx
// WRONG - imported as Router alias but used as BrowserRouter
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
// ...
return <BrowserRouter>...</BrowserRouter>  // ReferenceError!

// CORRECT - import matches usage
import { BrowserRouter, Routes, Route } from 'react-router-dom';
// ...
return <BrowserRouter>...</BrowserRouter>
```
**Solution:** Either use the alias consistently (`<Router>`) or import the name directly (`BrowserRouter`)

## Error 3: Vite Dev Server Not Serving Built Assets in Dev Mode
**Symptom:** Dashboard returns 200 but HTML has no `<script src="/assets/index-*.js">` tags - only `<script type="module" src="/src/main.tsx">`
**Context:** Vite dev mode serves source files via ES modules, not bundled assets. This is NORMAL for dev mode.
**Verification:** Check for React refresh scripts and `/@vite/client` in HTML - indicates Vite is working correctly.
**Action:** No fix needed - this is expected dev behavior. Build with `npm run build` for production bundles.

## Error 4: TypeScript Config - tsconfig.node.json noEmit Conflict
**Error:** `tsconfig.json: Referenced project 'tsconfig.node.json' may not disable emit.`
**Context:** Project references in tsconfig.json require referenced projects to have `noEmit: false` or be composite without noEmit
**Root Cause:** `tsconfig.node.json` had `"noEmit": true` but was referenced by main tsconfig
**Solution:** Either:
- Set `"noEmit": false` in tsconfig.node.json (but loses type-only checking benefit)
- Remove project reference from tsconfig.json (simpler for Vite projects)
- Keep noEmit: true but don't use project references

```json
// tsconfig.json - remove references for Vite projects
{
  "compilerOptions": { ... },
  "include": ["src"]
  // NO "references" field
}
```

## Error 5: Browser Caching Stale Dashboard Version
**Symptom:** Code fixes applied, server restarted, but browser shows old broken version (black screen, Router errors)
**Context:** Vite HMR updates but browser caches service worker, index.html, or JS modules
**Solutions (in order):**
1. Hard refresh: `Ctrl+Shift+R` (Windows/Linux) / `Cmd+Shift+R` (Mac)
2. Open in incognito/private mode: `Ctrl+Shift+N` / `Cmd+Shift+N`
3. Clear site data in DevTools: F12 → Application → Storage → Clear site data
4. Disable cache in DevTools: F12 → Network → check "Disable cache"

## Error 6: Vite HMR Connection Issues
**Symptom:** Console shows `[vite] connecting...` repeatedly or `WebSocket connection failed`
**Context:** Vite HMR WebSocket can't connect (proxy, firewall, wrong host)
**Solution:** Ensure Vite config has correct server settings:
```ts
// vite.config.ts
export default defineConfig({
  server: {
    host: '0.0.0.0',  // Listen on all interfaces
    port: 5173,
    hmr: {
      clientPort: 5173  // Match port for HMR WebSocket
    }
  }
});
```

## Dashboard Verification Script
Run this after starting services to verify all three are working:

```bash
#!/bin/bash
# verify-all-services.sh

API_URL="http://127.0.0.1:8000"
DASH_URL="http://localhost:5173"

echo "=== SuperGuard Services Verification ==="

# 1. API Health
echo -n "API Health: "
curl -s "$API_URL/health" | jq -r '.status' || echo "FAIL"

# 2. API Docs
echo -n "API Docs: "
curl -s -o /dev/null -w "%{http_code}" "$API_URL/docs" | grep -q 200 && echo "OK" || echo "FAIL"

# 3. Dashboard
echo -n "Dashboard: "
curl -s "$DASH_URL" | grep -q "root" && echo "OK (React app served)" || echo "CHECK MANUALLY"

# 4. Auth Flow
echo -n "Login Flow: "
TOKEN=$(curl -s -X POST "$API_URL/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@superguard.com","password":"testpass123"}' | jq -r '.access_token')
if [ "$TOKEN" != "null" ] && [ -n "$TOKEN" ]; then
  echo "OK (token: ${TOKEN:0:20}...)"
  # Test authenticated request
  curl -s -H "Authorization: Bearer $TOKEN" "$API_URL/api/v1/sites" | jq '. | length' | xargs -I {} echo "  Sites: {}"
else
  echo "FAIL"
fi

echo ""
echo "Dashboard: $DASH_URL"
echo "API: $API_URL"
echo "API Docs: $API_URL/docs"
```

## Key Pattern: Single Router Provider
**Rule:** In React Router v6+, exactly ONE `<BrowserRouter>` (or `<HashRouter>`, `<MemoryRouter>`) at the root of the app. All nested components use `<Routes>`, `<Route>`, `<Link>`, `<NavLink>` without additional router wrappers.

**Correct Structure:**
```
main.tsx: <BrowserRouter> → <App />
App.tsx: <Routes> → <Route path="..." element={<Page />} />
Pages: <Link to="/...">, <NavLink to="/...">, useNavigate()
```

**Incorrect Structure:**
```
main.tsx: <BrowserRouter> → <App />
App.tsx: <BrowserRouter> → <Routes> → ...  // DUPLICATE!
```