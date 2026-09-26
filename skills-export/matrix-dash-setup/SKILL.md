---
name: matrix-dash-setup
description: "Create Matrix dashboards for ParanoidX on custom port 5555."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [dashboard, matrix, cyberpunk, paranoidx]
    category: "devops"
---
# Matrix Dashboard Creation for ParanoidX

**Trigger:** Use when creating a Matrix/cyberpunk-themed dashboard for a ParanoidX project needing custom port isolation.

**What This Skill Does**

Creates a Matrix-style interactive dashboard for ParanoidX transport nodes, served on custom port 5555 from a dedicated `/home/thomas/Dash/` directory. Includes Matrix code rain background, dark cyberpunk theme, sidebar navigation, stats cards, and tables for transport status, system metrics, connections, and activity.

**Critical Pitfall — Path Handling**

⚠️ **ROOT-RELATIVE PATHS BREAK THE DASHBOARD**

The initial version used `/dashboard/assets/css/main.css` (root-relative), which failed because the HTTP server was configured to serve from `/home/thomas/Dash/`, not `/dashboard/`.

**Fix:** Always use **relative paths** from the serving directory root:
- ✅ `assets/css/main.css` — works when server serves from `/home/thomas/Dash/`
- ❌ `/dashboard/assets/css/main.css` — only works if server root IS `/dashboard/`

This applies to ALL asset references: CSS, JS, images, and any internal links.

**Step-by-Step Workflow**

1. **Create Directory Structure:**
   ```bash
   mkdir -p /home/thomas/Dash/assets/css /home/thomas/Dash/assets/js
   ```

2. **Write HTML (`/home/thomas/Dash/index.html`):**
   - Use relative paths: `assets/css/main.css`, `assets/js/main.js`
   - Include in `<head>`: `<link rel="stylesheet" href="assets/css/main.css">`
   - Include before `</body>`: `<script src="assets/js/main.js"></script>`

3. **Write CSS (`/home/thomas/Dash/assets/css/main.css`):**
   - Define Matrix color variables in `:root`
   - Style `#matrixCanvas` for code rain background
   - Design Matrix-themed sidebar, header, cards, tables, stats grid
   - Include animations: `.matrix-glow`, keyframes for drop effect

4. **Write JS (`/home/thomas/Dash/assets/js/main.js`):**
   - Initialize Matrix background: `initMatrixBackground()`
   - Setup sidebar: `initSidebar()` with `data-page` navigation
   - Update stats: `updateStats()` with simulated ParanoidX metrics
   - Initialize status: `initStatus()`

5. **Create Python Server (`/home/thomas/Dash/server.py`):**
   - Port 5555 to avoid conflicts
   - Serve from `/home/thomas/Dash/` directory
   - Start with: `cd /home/thomas/Dash && python3 server.py &`

6. **Start Server and Verify:**
   ```bash
   cd /home/thomas/Dash && python3 server.py &
   curl -s http://localhost:5555/ | head -3
   # Access: http://192.168.1.131:5555 (local) or http://100.115.139.104:5555 (Tailscale)
   ```

**Customization:**
- Change port in `server.py` `PORT = 5555` variable
- Modify theme colors in CSS `:root` variables
- Add more pages by creating `<div id="...-section">` blocks with `display: none` default, and navigation buttons with `data-page="pagename"`

**Verification:** After setup, `curl -s http://localhost:5555/` should return the full HTML with Matrix canvas and sidebar present.