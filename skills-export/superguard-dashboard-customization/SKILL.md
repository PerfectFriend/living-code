---
name: superguard-dashboard-customization
description: "SuperGuard dashboard: hide sidebar item, add banner."
---

# SuperGuard Dashboard Customization

## Description
Customize the SuperGuard web-dashboard sidebar and main view:
- Remove the "Dashboard" item from the left sidebar navigation.
- Add a clickable banner image above the main content that navigates to the dashboard route (`/`).
- Rebuild the frontend to apply changes.

This skill assumes you have the SuperGuard source code checked out at `/home/thomas/SuperGuard/web-dashboard`.

## Steps

1. **Backup the original file** (optional but recommended):
   ```bash
   cp /home/thomas/SuperGuard/web-dashboard/src/App.tsx /home/thomas/SuperGuard/web-dashboard/src/App.tsx.bak
   ```

2. **Edit `src/App.tsx`**:
   - Remove the dashboard entry from the `NAV_ITEMS` array.
   - Insert a `<div className="banner-container">` with an `<img>` pointing to `/banner.png` and an `onClick` handler that calls `navigate('/')` (from `react-router-dom`).
   - Place the banner div after the closing `</Sidebar>` tag and before the `<main>` tag.

   Example diff:
   ```diff
   -  { to: '/', icon: '📊', labelKey: 'nav.dashboard' },
   +  // Dashboard removed from sidebar; accessed via banner click
   ```
   And:
   ```jsx
   </Sidebar>
   +        <div className="banner-container" onClick={() => navigate('/')}>
   +          <img src="/banner.png" alt="Banner" style={{ width: '100%', height: '200px', objectFit: 'cover' }} />
   +        </div>
   <main className={...}>
   ```

3. **Add the banner image**:
   Copy your desired banner image (e.g., `layer-starry-night-sky.png`) to the public folder:
   ```bash
   cp /path/to/your/banner.png /home/thomas/SuperGuard/web-dashboard/public/banner.png
   ```

4. **Install frontend dependencies** (if not already):
   ```bash
   cd /home/thomas/SuperGuard/web-dashboard
   npm install
   ```

5. **Build the dashboard**:
   ```bash
   npm run build
   ```
   The output will be in the `dist/` folder.

6. **(Optional) Run in development mode** to verify:
   ```bash
   npm run dev
   ```
   Then open `http://localhost:5173` (or the port shown) and confirm:
   - The left sidebar lacks a "Dashboard" entry.
   - Clicking the banner navigates to the dashboard view.

## Pitfalls
- **TypeScript errors**: If you see errors like `TS1127: Invalid character` after editing, ensure you used straight quotes (`'`) and not curly quotes. The file must be valid TypeScript/JSX.
- **Missing `navigate` import**: The `navigate` hook comes from `react-router-dom`. It is already imported in `App.tsx` as `const navigate = useNavigate();`. Ensure you are inside the `App` component scope when using it.
- **Image path**: The banner image must be placed in `public/` so it is served at `/banner.png`. If you change the filename or location, update the `src` attribute accordingly.
- **Caching**: After rebuilding, clear browser cache or hard‑reload to see changes.

## References
- See `references/nvidia-vision-model.md` for how to use the NVIDIA nemotron-3-nano-omni-30b-a3b-reasoning model to describe UI mockups (like the sidebar image) before implementing changes.
- SuperGuard source structure: https://github.com/PerfectFriend/simplex-node/tree/main/apps/isle_app (note: the dashboard is part of the web‑dashboard, not the Flutter app).

## Related Skills
- `hermes-agent`: For configuring Hermes to use the NVIDIA vision model.
- `liveview`: If you need to monitor logs while developing.