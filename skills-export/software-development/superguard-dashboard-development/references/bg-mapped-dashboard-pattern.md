# BG-Mapped Dashboard Pattern (Matrix Design V61)

Design pattern: designer/GPT draws a static mockup image (header, sidebar, panel frames), agent maps invisible interactive zones + live API data on top using the same cover-fit coordinate mapping as login pages. Validated 2026-08-24 (SuperGuard MatrixDashboard V61).

## When to Use
- User provides a mockup image for a full page (dashboard, onboarding) and wants real data/interactivity over it.
- Mockup has drawn chrome (sidebar, headers, frames) but empty content areas.

## Workflow

1. **Analyze the mockup structurally first** (PIL/numpy), don't guess:
   - Image size (`Image.open().size`).
   - Green/text pixel masks: `(g>70) & (g>r*1.3) & (g>b*1.2)` for matrix-green designs.
   - Row/column projections → `group()` runs into y-bands = text lines / panel borders.
   - Long horizontal runs (>15% width) = panel frame edges; vertical line columns = sidebar/content split.
2. **Read text via vision fallback chain** — vision_analyze may 401 (bad aux key). Working chain:
   - NVIDIA API direct: key in `~/.hermes/.env` (`NVIDIA_API_KEY=`), endpoint `https://integrate.api.nvidia.com/v1/chat/completions`, model ID that WORKS: `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` (bare `nemotron-3-...` and `...ultra-253b-v1` return 404; `/v1/models` lists 0). Rate limit 16 req/worker → sleep between calls, retry 503.
   - Crop small regions per element and ask "Read the exact text. Text only." — whole-page prompts return empty/garbage.
   - If model still fails: structural analysis alone is often enough (positions from pixels, semantics from the app's routes).
3. **Distinguish chrome from content**: check pixel density per zone. Empty framed area = fill with live data yourself; drawn labels inside cells = place inputs/data AFTER the label's last x-pixel (measure text end with column projection).
4. **Map with cover formula** (see skill body): contentX/contentY/contentW/contentH from viewport aspect vs image aspect; `left = contentX + contentW*(srcX/SRC_W)`.
5. **Invisible hitboxes** for nav items: absolute buttons, transparent bg/border, `cursor:'pointer'`, zIndex above bg but below overlays.
6. **Live data layers**: absolutely-positioned divs with `whiteSpace:'pre-wrap'`, monospace green glow, mapped rects. Font size scales with contentH (`contentH * srcPx / SRC_H`).
7. **Keep old page reachable**: route old component to `/dashboard-old`, new to `/dashboard`.
8. **Version badge V{n} top corner, n++ every build** — user verifies deploys by badge change.

## Pitfalls
- Whole-image vision prompts return `[]`; per-crop prompts work.
- NVIDIA worker limit: `ResourceExhausted ... (16/16)` → wait 60–90s, don't hammer.
- Mockup text INSIDE input cells: input must start after label end, not at cell left edge.
- `tsc --noEmit` fails on unused vars (`TS6133`) — vite build tolerates them but fix before shipping.
- Multiple `npx serve` instances: new ones silently take random ports while :3000 serves stale dist. Check `lsof -i:3000` first; kill duplicates.

## Files (V61 session)
- `src/pages/MatrixDashboard.tsx` — pattern implementation (hitboxes + live panels)
- `public/dashboard-bg.png` — mockup served statically
