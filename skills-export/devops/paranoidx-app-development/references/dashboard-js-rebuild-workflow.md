# PXNode Dashboard JS — rebuild & runtime-verify workflow (validated 2026-08)

Session-proven patterns for rebuilding/verifying the ParanoidX dashboard frontend (`/home/thomas/ParanoidX/dashboard/assets/js/main.js`, served by Go node at `http://127.0.0.1:8000`).

## Pitfall: multi-part file writes OVERWRITE

Writing `main.js` in parts via separate tool calls: each `write_file` REPLACES the whole file — the last part silently wins and earlier parts are lost (this caused "dead sidebar / nothing renders" twice).

**Fix:** either append within ONE call (open file in `'a'` mode for parts 2..N), or save the current disk state to `/tmp/partN.js` before writing the next part, then concatenate at the end:
```python
shutil.copy2(main.js, "/tmp/part4.js")   # rescue current part
# ... write remaining parts with append mode ...
```
Always verify with `node --check <file>` AND compare served-vs-disk md5:
```bash
curl -s http://127.0.0.1:8000/dashboard/assets/js/main.js | md5sum
md5sum /home/thomas/ParanoidX/dashboard/assets/js/main.js
```

## Runtime verification harness (Node, real API)

Validate every page actually renders REAL data — no simulation tolerance:

1. Mock browser globals: `document` (cache elements by selector so repeated `querySelector('#main')` returns the SAME object — a fresh mock each call makes innerHTML reads come back empty), `window`, `location`, `history.pushState`, `localStorage`, `navigator.clipboard`.
2. Wrap `fetch`: prefix relative URLs with `http://127.0.0.1:8000`, keep `.json`/`.text` bound, propagate `set-cookie`.
3. Real login first: `POST /api/auth/login {username, password}` → response key is **`access_token`** (not `token`); set `D.token = lj.access_token` and capture cookie for subsequent calls.
4. Strip module-level auto-init before eval: `src.replace(/if\(document\.readyState===[\s\S]*$/, '\nglobal.__D=D;')`, then call `D.load(page, true)` per route.
5. Race each load against a 15s timeout; check rendered HTML length and that it's not stuck on `<div class="loading">`.

Baseline result (all 16 routes): dashboard 2.8k … logs 78k chars, total ~167 KB, zero stuck/error pages.

## Known API shapes

- Auth: cookie session + optional `Authorization: Bearer <access_token>`; token TTL 900s.
- Endpoints used by pages: `/api/health`, `/api/version`, `/api/user/profile`, `/api/auth/pin/*`, `/api/paranoidx/{status,logs}`, `/api/transport/info`, `/api/onion/check`, `/api/bridge/{status,start,stop,start-vpn1,...}`, `/api/config/{list,upload,use,delete,import-url,auto,scan,fetch-subs,system,wipe,reset}`, `/api/admin/{invites,users,audit-logs,stats,metrics/system,system-logs,restart}`, `/api/logs`. Verify against `cmd/ParanoidX/main.go` router before adding UI.

## Harness debugging tip

If a test reports "RENDER ok" but 0 chars: it's almost always reading the wrong element key (e.g. `elements['main']` vs `elements['#main']`) — print `Object.keys(elements)` with innerHTML lengths before suspecting the app code.
