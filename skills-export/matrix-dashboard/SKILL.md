---
name: matrix-dashboard
description: "Create Matrix/cyberpunk-themed web dashboards with code rain background, custom styling, and deploy on a custom port to avoid service conflicts."
category: frontend-design
---

# Matrix Dashboard Skill

**Trigger:** Use when creating a Matrix/cyberpunk-themed web dashboard with code rain background, custom styling, and separate HTTP server deployment on a non-default port.

**One-line behavior:** Creates a Matrix-style dashboard with code rain background, neon cyberpunk aesthetics, sidebar navigation, and multiple page sections deployable on a custom port (default 5555).

## Purpose

This skill guides the creation of Matrix-styled dashboards for projects like ParanoidX, with:
- Code rain background animation on HTML5 canvas
- Dark theme with cyan/green/amber/purple neon accents
- Fixed sidebar navigation with page section toggling
- Multiple content pages (Dashboard, Transport, Monitoring, Administration, Settings)
- Custom Python HTTP server deployment on configurable port
- Separate folder structure to avoid conflicts with existing dashboards

## Steps

### 1. Create Directory Structure
```bash
mkdir -p Dash/assets/css Dash/assets/js Dash/assets/images
```

### 2. Write index.html
Create `/home/thomas/Dash/index.html` with:
- `<canvas id="matrixCanvas">` for code rain background
- Fixed sidebar with `.sidebar` class and navigation buttons
- Main content area with `.main` class
- 5 page sections: dashboard, transport, logs, invites, settings
- Dynamic page loading via `data-page` attributes on nav items

### 3. Create assets/css/main.css
Styling includes:
- `:root` with Matrix color variables (`--accent-cyan: #00d4ff`, `--accent-green: #00ff88`, etc.)
- `.matrix-container` positioning and canvas setup
- `.dashboard-overlay` layering the dashboard over the background
- Sidebar styling with Matrix neon accents and hover effects
- Header with status indicator and pulse animation
- Card components with shadow and hover transitions
- Stats grid layout with auto-fit columns
- Table styling with zebra striping
- Badge components for status indicators
- Keyframe animations: `matrixDrop`, `pulseStatus`, `fadeIn`
- Respect `prefers-reduced-motion` media query

### 4. Create assets/js/main.js
JavaScript functionality:
- `initMatrixBackground()` - canvas animation loop with falling characters
- `initSidebar()` - click handlers for nav items, active state management
- `initPages()` - show/hide page sections based on `data-page` attribute
- `updateStats()` - populate stat cards with realistic Metrics
- `initStatus()` - pulse the online status dot
- Event listeners for window resize (canvas redraw)

### 5. Write server.py
Create `/home/thomas/Dash/server.py`:
- Python `http.server` with `TCPServer` allowing address reuse
- Serves files from the Dash directory
- Prints startup banner with URL and port
- Runs in background mode
- Can be stopped with Ctrl+C

### 6. Populate Page Sections
Each page section (dashboard-section, transport-section, logs-section, invites-section, settings-section) contains:
- Card components with headers and bodies
- Stats grids with value/label/trend displays
- Tables for peers, connections, logs, activity
- Badge components for status colors
- Form elements for settings

## Key Features

- **Matrix code rain** - falling green characters on `<canvas>` element
- **Cyberpunk color palette** - predefined `--accent-*` CSS variables
- **Fixed sidebar** - 280px width, sticky `position: sticky`, z-index 100
- **Sticky header** - 68px tall, matches sidebar width
- **Responsive design** - collapses gracefully on narrow screens
- **Multiple page sections** - toggle visibility via nav clicks
- **Custom port** - default 5555, avoids conflicts with other services
- **Separate folder** - isolated `Dash/` directory, never modify ParanoidX dashboard
- **Background server** - Python HTTP runs silently in background
- **Reduced motion support** - honors `prefers-reduced-media-query`

## Pitfalls

- **Port conflicts** - Always use custom port (5555 recommended) when running alongside other services
- **Folder isolation** - Create separate `Dash/` directory; never edit `/home/thomas/ParanoidX/dashboard/` directly
- **Server blocking** - Python HTTP server runs in background; use `background=true` flag
- **Canvas sizing** - Matrix canvas must resize on window resize; always add resize listener
- **Animation performance** - Keep matrix drop update rate reasonable (35ms interval shown)
- **Reduced motion** - Respect `prefers-reduced-motion: reduce` media query
- **Sidebar width** - Fixed 280px; don't override without adjusting main content margin
- **Header height** - Fixed 68px; main margin-top must match

## Support Files (auto-generated)

This skill references the following support files that should exist in the skill directory:

- `references/matrix-dashboard-techniques.md` - condensed notes on code rain, theming, server setup
- `templates/dashboard-index.html` - starter HTML file skeleton
- `templates/dashboard-css-main.css` - starter CSS variable and framework snippet
- `templates/dashboard-js-main.js` - starter JavaScript animation snippet
- `scripts/start-dashboard.sh` - script to start the dashboard server with proper flags

## Example

```bash
# Full setup sequence:
mkdir -p /home/thomas/Dash/assets/css /home/thomas/Dash/assets/js
# (copy HTML, CSS, JS from this skill)
cd /home/thomas/Dash
python3 server.py &  # Runs on port 5555
# Visit: http://localhost:5555
```

Or using the skill directly:
```
hermes create-dashboard --name paranoidx-matrix --port 5555
```