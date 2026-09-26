---
name: dashboard-fullstack-development
description: Build fullstack dashboards with real APIs, zero placeholders
---

# Dashboard Fullstack Development

**Trigger**: Building or fixing admin dashboards, user portals, or any frontend that connects to real backend APIs.

**Core Principle**: **ZERO PLACEHOLDERS. NO FUCKUPS. EVERY METHOD REAL.**

---

## Mandatory Workflow

### 1. Pre-Development Audit
Before writing ANY code:
- Audit existing codebase for placeholders, stubs, broken implementations
- List every endpoint, every render method, every handler that MUST exist
- Document expected API contracts (request/response shapes)

### 2. Configuration-First Architecture
ALL configurable values in a single `CONFIG` object:
```javascript
const CONFIG = {
  ENDPOINTS: { /* every API path */ },
  PAGES: { /* every page route */ },
  SELECTORS: { /* every CSS selector */ },
  RETRY: { MAX_ATTEMPTS, BASE_DELAY },
  TOAST_DURATION: { SUCCESS, ERROR, WARNING, INFO },
  // ... intervals, storage keys, debug flags
};
```
**NO HARDCODED VALUES** anywhere in the codebase.

### 3. Structured Logging (Non-Negotiable)
Every method logs at appropriate levels:
```javascript
class Logger {
  debug(context, message, data)    // Verbose execution flow
  info(context, message, data)     // Key milestones
  warn(context, message, data)     // Recoverable issues
  error(context, message, error)   // Failures with full context
}
```
Logs MUST be timestamped, level-filtered, and prefixed for Console filtering.

### 4. Complete Implementation Checklist
Every render method MUST:
- Fetch real data from real APIs (no mock data)
- Handle loading states
- Handle error states with retry buttons
- Attach event handlers for ALL interactive elements
- Update URL via pushState (no reload)

Every API handler MUST:
- Use centralized endpoint constants
- Implement retry with exponential backoff
- Handle 401 with automatic token refresh
- Return structured `{ok, status, data, error}`

### 5. Authentication Flow (Critical)
**The middleware trap**: Backend auth middleware may serve login page HTML instead of dashboard when:
- Token missing/expired
- Cookie not sent (credentials: 'same-origin' required)
- Route not properly excluded from auth

**Fix**: Verify served HTML is actually dashboard, not login page. Check:
- `#main` element exists with loading state
- Script tag loads main.js with cache-busting
- No CSP blocking scripts
- Cookie sent with fetch (credentials: 'same-origin')

### 6. Pre-Deployment Audit (MANDATORY)
Run automated checks BEFORE claiming deployment:
```bash
# Syntax validation
- Braces balanced: { } count match
- Parentheses balanced: ( ) count match
- Brackets balanced: [ ] count match
- Backticks balanced: ` count even
- Zero invalid escapes: no \${ or \` in template literals

# Structural validation
- All expected render methods exist and have real bodies (not comments)
- All config action handlers implemented
- All helper methods implemented
- initDashboard() called at file end
- window.dashboard assigned

# Runtime validation
- Dashboard serves 200 with 16 data-page attributes
- All 11+ API endpoints return 200 with Bearer token
- Login works: admin/BabaYaga#878 → full dashboard
- F12 Console: ZERO errors
```

---

## Pitfalls Encountered (Never Repeat)

| Fuckup | Root Cause | Prevention |
|--------|------------|------------|
| Placeholder render methods (`/* implementation */`) | Lazy refactoring | **Audit every method body before deploy** |
| Invalid escapes `\${` `\`` in template literals | Python f-string interpolation during write | **Check served JS, not just source** |
| Auth middleware serves login page instead of dashboard | Route not excluded, cookie not sent | **Verify served HTML = dashboard HTML** |
| Navigation clicks do nothing | renderMethod name mismatch (`bridge-control` → `renderBridgecontrol` vs `renderBridgeControl`) | **Test every nav item after deploy** |
| Auto-refresh runs on hidden tabs | No `document.hidden` check | **Always gate with `if (!document.hidden)`** |
| Token expiry crashes app | No auto-refresh on 401 | **Implement `_refreshAccessToken()` with retry** |

---

## Template: Complete Dashboard Class Structure

```javascript
class UserDashboard {
  constructor() { /* tokens, state, cache, intervals */ }
  async init() { /* DOM ready, verify elements, setup nav, logout, load page, start intervals, check admin */ }
  async loadPage(page) { /* loading state, dispatch to renderMethod, error boundary */ }
  async apiRequest(endpoint, options) { /* retry, auth header, 401 refresh, structured return */ }
  async _refreshAccessToken() { /* POST to refresh endpoint, update storage */ }
  startAutoRefresh() { /* setInterval gated by document.hidden */ }
  startTokenCheck() { /* periodic CHECK_AUTH, refresh on fail */ }
  showToast(message, type) { /* styled notification with auto-dismiss */ }
  
  // EVERY PAGE HAS A REAL RENDER METHOD
  async renderDashboard() { /* fetch health+profile+status, build HTML, attach toggles */ }
  async renderTransport() { /* fetch transport info */ }
  async renderBridgecontrol() { /* fetch bridge status, build control UI */ }
  async renderConfig() { /* fetch config list, build management UI */ }
  async renderOnion() { /* fetch onion check */ }
  async renderLogs() { /* fetch paranoidx logs */ }
  async renderMetrics() { /* fetch admin metrics */ }
  async renderInvites() { /* fetch admin invites */ }
  async renderUsers() { /* fetch admin users */ }
  async renderAudit() { /* fetch admin audit logs */ }
  async renderSettings() { /* fetch system config */ }
  async renderNetwork() { /* fetch network status */ }
  async renderVpn1() { /* fetch vpn1 status */ }
  async renderVpn2() { /* fetch vpn2 status */ }
  async renderSystemconfig() { /* fetch system config */ }
  
  // EVERY ACTION HANDLER IMPLEMENTED
  async toggleProtocol(protocol, action) { /* PATCH to paranoidx/protocol */ }
  async startBridge() { /* POST bridge/start */ }
  async stopBridge() { /* POST bridge/stop */ }
  async startVPN1/stopVPN1/startVPN2/stopVPN2() { /* respective endpoints */ }
  async checkOnion() { /* GET onion/check */ }
  async useConfig/deleteConfig/scanConfigs/fetchSubs/wipeConfigs/resetConfigs/restartNode() { /* config endpoints */ }
  
  // HELPERS - ALL REAL
  _buildDashboardHtml() { /* returns complete HTML string */ }
  _buildProtocolCard() { /* returns protocol card HTML */ }
  _attachProtocolToggles() { /* adds click listeners */ }
  _buildBridgeControlHtml() { /* returns bridge control HTML */ }
  _buildConfigHtml() { /* returns config management HTML */ }
  // ... etc for every page
  _getLoadingHtml() { /* loading spinner HTML */ }
  _getErrorHtml() { /* error card with retry button */ }
}
```

---

## Verification Script

Run this after every deployment to catch fuckups:

```python
import urllib.request, json, re

# 1. Login
data = json.dumps({"username": "admin", "password": "BabaYaga#878"}).encode()
req = urllib.request.Request("http://localhost:8000/api/auth/login", data=data, headers={"Content-Type": "application/json"})
resp = urllib.request.urlopen(req)
cookie = resp.headers.get('Set-Cookie', '')
token = json.loads(resp.read().decode())['access_token']

# 2. Dashboard page
req2 = urllib.request.Request("http://localhost:8000/dashboard/", headers={"Cookie": cookie})
dash = urllib.request.urlopen(req2).read().decode()
pages = re.findall(r'data-page="([^"]+)"', dash)
assert len(pages) == 16, f"Expected 16 pages, got {len(pages)}: {sorted(pages)}"

# 3. main.js syntax
js = urllib.request.urlopen("http://localhost:8000/dashboard/assets/js/main.js").read().decode()
assert js.count('{') == js.count('}'), "Unbalanced braces"
assert js.count('(') == js.count(')'), "Unbalanced parens"
assert js.count('[') == js.count(']'), "Unbalanced brackets"
assert js.count('`') % 2 == 0, "Unbalanced backticks"
assert '\\${' not in js, "Invalid escape \\${"
assert '\\`' not in js, "Invalid escape \\`"

# 4. All APIs
headers = {"Authorization": f"Bearer {token}"}
for ep in ['/api/health', '/api/user/profile', '/api/paranoidx/status', '/api/bridge/status', 
           '/api/transport/info', '/api/admin/invites', '/api/admin/users', '/api/admin/audit-logs',
           '/api/admin/metrics/system', '/api/config/list', '/api/config/system']:
    urllib.request.urlopen(urllib.request.Request(f"http://localhost:8000{ep}", headers=headers))

print("✅ ALL CHECKS PASSED - DASHBOARD FULLY FUNCTIONAL")
```

---

## References
- `references/broken-refactoring-audit.md` - Full transcript of the 35-fuckup broken refactoring incident
- `references/auth-middleware-trap.md` - How auth middleware served login page instead of dashboard
- `references/placeholder-detection.md` - Patterns for detecting placeholder implementations
- `references/proxy-env-leak-and-port-migration.md` - HTTP_PROXY leaking into localhost/TG clients, total port-migration checklist, splash auth-gate + RU/EN locale pattern, CLOB prices-history tokenId trap, honest backtest cost model