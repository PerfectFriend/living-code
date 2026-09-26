# SuperGuard Dashboard Development Patterns

## Local Development Without Docker

**Dashboard (React + Vite):**
```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
npx serve -s dist -l 3000
```

**API (FastAPI):**
```bash
cd /home/thomas/SuperGuard/superguard-api
pip install --break-system-packages -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 3001
```

**PostgreSQL + Redis + MediaMTX** — keep in Docker (infrastructure only).

## Precise CSS Positioning for Overlay Mapping

Use `calc()` with percentage + pixel offsets for pixel-perfect alignment over background images:

```tsx
// Centered container with offsets
<form className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-full max-w-md px-4 flex flex-col gap-6 translate-y-[40px]">

// Individual cell: narrowed by 50px, shifted right 70px
<motion.div
  className="mx-auto"
  style={{ width: 'calc(70% - 50px)', marginLeft: 'calc(15% + 70px)' }}
>
```

**Gap control:** `gap-6` = 1.5rem (24px) between cells.

## Matrix/Hacker Input Styling

```tsx
style={{
  background: 'rgba(127, 29, 29, 0.4)',
  border: 'none',
  boxShadow: 'none',
  fontSize: '1.5rem',                    // 50% larger
  color: '#00ff41',                       // Matrix green
  fontFamily: '"JetBrains Mono", "Fira Code", "Source Code Pro", monospace',
  textShadow: '0 0 10px #00ff41, 0 0 20px #00ff41',  // Green glow
  letterSpacing: '0.1em'                  // Terminal look
}}
```

Remove `text-white` from className — color comes from inline style.

## Service Worker Cache Busting

`npx serve` registers a Service Worker. After rebuild:
- **Hard refresh:** `Ctrl+Shift+R`
- Or kill/restart serve process

## Iterative UI Adjustment Workflow

1. Edit source → `npm run build` → kill serve → restart serve → verify
2. Each adjustment: patch → build → deploy → test
3. Use `translate-y-[Npx]` on form container for vertical shifts
4. Use `calc(percentage ± pixels)` on individual cells for horizontal shifts
5. Use `gap-N` on form for vertical spacing between cells

## Authentication Flow

- Login: `POST /api/v1/auth/login` with `username` + `password`
- Returns `access_token` + `refresh_token`
- On success: `navigate('/dashboard')`
- Enter key on password field triggers submit
- Register button (3rd cell) → `navigate('/register')`