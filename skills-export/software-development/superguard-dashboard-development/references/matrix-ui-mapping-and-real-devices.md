# Matrix UI mapping (V63+) + WS/Tuya/Telegram fixes — verified 2026-08-24

Session-verified patterns from Login V47→V58, Onboarding V59-V60, Dashboard V61-V64 cycle.

## 1. Letterbox stage + percent mapping REPLACES pixel cover-math

For full-design bg mockups (whole page drawn in one image). Container holds exact
aspect ratio of the source image; bg stretches 1:1 into it; element coords become
percents — drift is mathematically impossible at any window size.

```jsx
<div style={{ position:'fixed', inset:0, background:'#000',
              display:'flex', alignItems:'center', justifyContent:'center' }}>
  <div style={{ position:'relative', aspectRatio:`${SRC_W} / ${SRC_H}`,
                maxWidth:'100vw', maxHeight:'100vh', width:'100vw', overflow:'hidden' }}>
    <img src="/bg.png" style={{ position:'absolute', inset:0,
         width:'100%', height:'100%', objectFit:'fill' }} />
    {/* children positioned in % */}
  </div>
</div>
```

```js
const at = (x, y, w, h) => ({
  position: 'absolute',
  left: `${(x / SRC_W) * 100}%`, top: `${(y / SRC_H) * 100}%`,
  width: `${(w / SRC_W) * 100}%`, height: `${(h / SRC_H) * 100}%`,
});
const fs = (px) => `clamp(9px, ${(px/SRC_H)*100}vh, ${(px/SRC_W)*100*1.7778}vw)`;
```

Pixel cover-math (contentX/contentW branches) was tried first on the dashboard and
the user rejected the result as "поехавший" — percent approach passed immediately.
Keep cover-math only when bg must bleed full-viewport (no letterbox bars).

### Measuring mockup coordinates without vision models (PIL+numpy)
- Field borders: rows containing long (>120px) runs of bright pixels.
- Green text blocks: mask `(g>70)&(g>r*1.3)&(g>b*1.2)`, group y-rows.
- Input start = end of drawn label inside the cell + small gap (labels are PART
  of the bg image — inputs must not cover them).
- Vision fallback for reading text: NVIDIA API, model id MUST be
  `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` (bare id → 404); key from .env;
  sleep between requests (503 ResourceExhausted under burst).

## 2. Pitfalls that each cost real debugging time

- **CSS `!important` overrides inline styles**: a global `font-size:24px !important`
  silently killed per-field inline sizes. Never mix !important base rules with
  inline per-element sizing.
- **Перепутанные ветки cover**: wide window → image stretches by WIDTH (top/bottom
  cropped), contentY negative. Stable up/down drift = swapped branches.
- **Dropdown closes instantly**: button click bubbles to the window close-listener.
  Put `onClick={e => e.stopPropagation()}` on the menu container; close via
  window click listener only.
- **Deploy verification**: incrementing red badge `V{n}` top-corner every build.
  Without it you debug a stale bundle while "fixing" already-fixed code.
- **Service worker serves stale bundles**: unregister registrations on mount +
  hard refresh.
- **Multiple `npx serve -l 3000`**: later instances silently bind random ports;
  user keeps viewing the old server. Check `lsof -i:3000` before starting; kill dupes.
- **Browser autofill**: `autocomplete="off"` alone loses to Chrome. Use
  `autoComplete="new-password"` + neutral `name=` (`sg-pass` not `password`) +
  off-screen honeypot inputs with the juicy names.

## 3. WebSocket 403 — double root cause

Backend mounts the ws router under the API prefix. Two independent bugs made every
connection fail with 403:
1. Frontend sent no JWT (backend validates `?token=` query param).
2. Frontend path was `/ws/{site_id}` — correct path is **`/api/v1/ws/{site_id}`**.

Verified by handshake test:
```
GET /api/v1/ws/test-site?token=<jwt>  → 101 Upgrade OK
GET /ws/test-site?token=<jwt>         → 403
```

Frontend builder (all 6 specialized hooks share it):
```ts
export function buildWsUrl(siteId: string, port = 3001): string {
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
  const token = localStorage.getItem('auth_token') || '';
  const base = `${proto}//${location.hostname}:${port}/api/v1/ws/${siteId}`;
  return token ? `${base}?token=${encodeURIComponent(token)}` : base;
}
```

Lesson: when a REST API works but its WebSocket twin 403s, check BOTH auth and
path prefix — routers mounted under a prefix change ws paths too.

## 4. Tuya actuator credentials — recovery + config gotchas

Symptoms: plugs ping fine, TCP 6668 open, but API reports offline forever.

Root causes found (both must hold):
1. Config contained PLACEHOLDER keys (`bf1234567890abcdef`,
   `abcdefghijklmnop`) — device silently ignores requests (empty reply).
2. `ip` field was nested `{"ip": "192.168.1.129"}` — must be a FLAT string.

**Key recovery recipe** (keys are rarely lost, just scattered):
```bash
# device_ids live in docs/specs; grep whole home dir incl. sqlite binaries
grep -rl "<device_id>" ~ --include="*.md" --include="*.env*" 2>/dev/null
strings superguard-api/superguard.db | grep -o '"local_key": "[^"]*"'
```
Old session dumps, curator backup blobs, and the sqlite file itself carry past
configs even after the DB row was overwritten with placeholders.

**Verify keys directly before touching the DB:**
```python
import tinytuya
d = tinytuya.OutletDevice(dev_id, address=ip, local_key=key, version=3.4)
print(d.status())   # dps dict present = keys good
```

**Write config back THROUGH THE API (PATCH), never direct sqlite UPDATE** —
the API encrypts `local_key/device_id/ip` with Fernet (SG_ENC_KEY); a raw DB
update stores plaintext that decrypt_dict then mangles. Note PATCH triggers a
sync health-check → can take >30s; use generous HTTP timeouts.
Known-good creds also stored in repo: `SuperGuard/ACTUATORS_KEYS.txt`.

Real values (verified working 2026-08-24):
- Свет/plug1: dev `bfd23bfc0bdd93b6904c3s`, key `m+<ri=H[/r9./v;w`, ip 192.168.1.129
- Климат/plug2: dev `bfbb8aef4f24f1e958yzxr`, key ``v[M.[|`MXci/^R6}``, ip 192.168.1.128

## 5. Telegram bot — stubs vs real actions

Found hardwired `localhost:8080` (dead port; real API is 3001) and fake creds
(`admin@example.com/admin123`) inside the bot service. Menu buttons edited
message text but did nothing.

Fix pattern: one authorized-request helper + real calls from callbacks:
```python
async def _api_request(method, path, payload=None):
    # login -> token -> request with Bearer -> (status, json)
```
Buttons map to real endpoints: alarm auto-mode → PUT site, trigger-test → POST
alarms, clear-all → ack loop over fetched alarms with success/fail count.

Also note: python-telegram-bot runs polling inside the API process — code edits
require an API service restart to take effect.

Related refs: `tuya-integration.md`, `actuator-health-service.md`,
`scalable-onboarding-mapping.md` (older pixel approach this supersedes).