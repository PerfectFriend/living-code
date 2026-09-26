# Vanilla JS Dashboard Runtime Debugging — Root Cause Chain (2026-08-23)

Continuation of `dashboard-syntax-fixes-2026-08-23.md`. That session fixed syntax errors but the
dashboard STILL showed "Loading dashboard..." forever with a non-functional sidebar menu. This
session found the real runtime causes. Read both together.

## Root Cause Chain (in discovery order)

### 1. Constructor never called `init()` (THE main bug)
A "refactored" `main.js` had:
```js
class UserDashboard {
  constructor() {
    this.token = localStorage.getItem(...);
    // ... state init only ...
  }
  async init() { /* all setup + loadPage */ }
}
function initDashboard() {
  window.dashboard = new UserDashboard();   // created instance...
  // ...but NEVER called .init()!
}
```
Result: instance existed, zero setup ran, initial `<div>Loading dashboard...</div>` stayed forever,
nav click handlers were never attached → menu visible but dead.

**Fix:** make `initDashboard` async and await init:
```js
async function initDashboard() {
  if (window.dashboard) return;
  window.dashboard = new UserDashboard();
  await window.dashboard.init();
}
initDashboard().catch(e => console.error('init failed', e));
```
Pitfall: do NOT put `this.init()` inside the constructor — an un-awaited async call swallows all
errors silently. Keep init() invocation at the module level where `.catch()` can log it.

### 2. `fetch()` without `credentials` does NOT store HttpOnly Set-Cookie
Login page did:
```js
const resp = await fetch('/api/auth/login', { method:'POST', headers:{...}, body:... });
// server responds with Set-Cookie: access_token=...; HttpOnly; SameSite=Lax
window.location.href = '/dashboard/';
```
Without `credentials: 'same-origin'`, the browser ignores Set-Cookie → redirect hits `/dashboard/`
with NO cookie → Go `OptionalAuth` finds no user → serves **login.html again** instead of dashboard.

**Fix:** add `credentials: 'same-origin'` to EVERY fetch that must participate in cookie auth.

### 3. Dead cache-buster kept stale broken JS alive
dashboard.html had `<script src="/dashboard/assets/js/main.js?v=1787511901">` with a FIXED version.
All fixes to main.js on disk were invisible: Firefox kept serving the cached old broken copy.
Symptom: you verify the served file with curl (correct), user's browser still crashes on old code.

**Fix:** bump the query param every deploy:
```python
import re, time
content = re.sub(r'(main\.js\?v=)\d+', rf'\g<1>{int(time.time())}', content)
```
Do this in BOTH copies: repo `dashboard/pages/dashboard.html` AND deployed
`~/.local/share/ParanoidX/dashboard.html`.

## Verification technique: prove JS works BEFORE blaming the browser

### Step 1 — syntax gate (fast, catches everything parse-level)
```bash
node --check /home/thomas/ParanoidX/dashboard/assets/js/main.js && echo SYNTAX_OK
```

### Step 2 — runtime simulation harness (catches logic/init bugs)
Write a Node script mocking the browser globals, then eval the real main.js:
```js
global.document = {
  readyState: 'complete',
  querySelector: sel => sel === '#main' ? {innerHTML:'',classList:{toggle(){},add(){},remove(){}}} : null,
  querySelectorAll: () => [],
  addEventListener(){}, hidden:false,
  createElement: () => ({ set textContent(v){}, get innerHTML(){return '';} }),
};
global.window = { location:{pathname:'/dashboard/'}, history:{pushState(){}}, addEventListener(){} };
global.localStorage = { _d:{}, getItem(k){return this._d[k]??null}, setItem(k,v){this._d[k]=v}, removeItem(k){delete this._d[k]} };
global.fetch = async url => ({ ok:true, status:200, headers:{get:()=>'application/json'}, json:async()=>({}) });

eval(require('fs').readFileSync('/path/to/main.js','utf8'));
setTimeout(() => {
  console.log(global.window.dashboard ? 'DASHBOARD CREATED' : 'NO DASHBOARD INSTANCE');
  process.exit(0);
}, 2000);
```
Run: `node /tmp/test_dashboard.js`

In this session the harness printed the full healthy lifecycle:
script load → initDashboard → init → _verifyDomElements → _setupNavigation → loadPage →
renderDashboard → 3 parallel fetches → innerHTML set → auto-refresh + token-check started.
That PROVED the current code was fine and the only remaining variable was the stale browser cache
(→ fix #3). Without the harness we would have kept "fixing" working code blindly.

### Step 3 — HTTP-layer verification (curl with cookie)
```bash
# cookie must round-trip or /dashboard/ serves the LOGIN page instead
COOKIE=$(curl -si -X POST localhost:8000/api/auth/login -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"..."}' | grep -i '^set-cookie' | sed 's/[Ss]et-[Cc]ookie: //')
curl -s -H "$COOKIE" localhost:8000/dashboard/ | grep -o '<title>[^<]*</title>'
# expect: PXNode • Dashboard   (if you see PXNode • Вход → cookie not accepted)
```

## Auth middleware asymmetry (Go backend, matters for JS design)
| Middleware | Checks | Used for |
|---|---|---|
| `OptionalAuth` | Authorization header **OR** access_token cookie; never rejects | HTML pages (`/dashboard/`, `/transport/`, ...) |
| `RequireAuth` | Authorization Bearer header ONLY; 401 otherwise | `/api/*` data endpoints |

Consequence: a valid cookie renders the dashboard HTML, but ALL API calls still need
`Authorization: Bearer <localStorage.access_token>`. Cookie alone gets 401 on `/api/user/profile`.
Dashboard JS must read the token from localStorage (set by login page) AND send
`credentials: 'same-origin'`.

## Process law from the user (violations = "НАЁБКИ")
- Never ship render methods / handlers containing `/* implementation */` stub comments.
- Before claiming "deployed & working": audit your own file for stub bodies, then run the
  syntax gate + runtime harness. Report what is REAL and what is not — explicitly.
- The user distinguishes strictly between "работает" and "заглушка"; any stub discovered later
  destroys trust more than an honest "not implemented yet".
