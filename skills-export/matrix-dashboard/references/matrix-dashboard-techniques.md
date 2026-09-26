# Matrix Dashboard Techniques

## Code Rain Background

The Matrix code rain is implemented using an HTML5 `<canvas>` element with the following approach:

1. **Canvas Setup**: Set canvas width to `window.innerWidth` and height to `window.innerHeight`, with a resize listener to update on window changes.

2. **Drop Positions**: Create an array of drop positions, one per column. Number of columns = `Math.floor(canvas.width / fontSize)` where fontSize is typically 16px.

3. **Animation Loop**: Use `setInterval(draw, 35)` for ~60fps animation. Each frame:
   - Clear with semi-transparent rect for trailing effect: `ctx.fillStyle = 'rgba(10, 14, 20, 0.1)'`
   - Draw random Matrix characters at each column position
   - Increment drop position: `drops[i] += fontSize / 4`
   - Reset drops that go off-screen with random start

4. **Character Pool**: Use a string of Cyrillic/Japanese characters plus numbers/letters: `'アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'`

5. **Styling**: 
   - `ctx.fillStyle = '#00ff88'` for neon green
   - `ctx.font = '16px Courier New, monospace'`
   - `ctx.fillText(text, x, y)` to draw each character

## Cyberpunk Color Palette

Define CSS variables in `:root` for consistent theming:

```css
:root {
  --bg-primary: #0a0e14;
  --bg-secondary: #111820;
  --bg-tertiary: #1a2330;
  --bg-card: #151d2a;
  --bg-hover: #1e2a3a;
  
  --fg-primary: #e8f0f8;
  --fg-secondary: #a0b8d0;
  --fg-muted: #688098;
  
  --accent-cyan: #00d4ff;
  --accent-green: #00ff88;
  --accent-amber: #ffb800;
  --accent-red: #ff3355;
  --accent-purple: #b877ff;
  
  --border-color: #2a3a4a;
  --border-light: #3a4a5a;
  
  --shadow-sm: 0 2px 8px rgba(0,0,0,0.3);
  --shadow-md: 0 4px 16px rgba(0,0,0,0.4);
  --shadow-lg: 0 8px 32px rgba(0,0,0,0.5);
  
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  
  --transition: 0.2s ease;
  
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
  --font-ui: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}
```

## Key Animations

### matrixDrop Keyframe
```css
@keyframes matrixDrop {
  0% { transform: translateY(0) opacity(1); }
  100% { transform: translateY(100vh) opacity(0); }
}
```
Used for individual character animation with random start positions.

### pulseStatus Keyframe
```css
@keyframes pulseStatus {
  0%, 100% { opacity: 0.6; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.2); }
}
```
Applied to status dots to make them pulse gently.

### Respecting Reduced Motion
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0s !important;
    transition-duration: 0s !important;
  }
}
```
Honors user accessibility preferences.

## Python HTTP Server

The `server.py` uses Python's built-in `http.server` module:

```python
import http.server
import socketserver
import os
import sys

PORT = 5555
DIRECTORY = "/home/thomas/Dash"

class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True
    allow_reuse_port = True

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    
    def log_message(self, format, *args):
        pass  # Suppress default logging

def main():
    # Print banner, then serve forever
    httpd.serve_forever()

if __name__ == "__main__":
    main()
```

Key points:
- `allow_reuse_address = True` prevents "Address already in use" errors
- `allow_reuse_port = True` allows multiple instances
- `directory=DIRECTORY` serves from the correct folder
- `log_message` override suppresses verbose output

## Pitfalls & Solutions

| Problem | Solution |
|---------|----------|
| Port already in use | Use `allow_reuse_address = True` and `allow_reuse_port = True` in server class |
| Canvas not resizing | Always add `window.addEventListener('resize', resizeCanvas)` |
| Server won't start | Ensure Python 3 is available; check port isn't firewall-blocked |
| CSS variables not applying | Verify `:root` is at the top of the CSS file |
| Sidebar overflow | Keep sidebar at 280px; main content margin-left must match |
| Header height mismatch | Header is 68px; main margin-top must be exactly 68px |
| Code rain too fast/slow | Adjust `setInterval(draw, 35)` delay (lower = faster) |
| Too many console errors | Suppress `log_message` in handler; check canvas context availability |
| Page looks broken on mobile | Test width < 400px; sidebar may need to collapse |
| Memory leaks from intervals | Clear intervals on page unload (`window.onbeforeunclear = () => clearInterval(id)`) |

## Folder Structure

```
Dash/
├── index.html          # Main HTML file
├── server.py           # Python HTTP server
├── assets/
│   ├── css/
│   │   └── main.css    # all styles
│   ├── js/
│   │   └── main.js     # all script logic
│   └── images/         # optional icons/images
└── (other pages/sections loaded dynamically)
```

Never place Dash/ inside /home/thomas/ParanoidX/ - keep them completely separate to avoid conflicts.

## Browser Compatibility

- Chrome/Edge: Full support (canvas, CSS grid, flexbox)
- Firefox: Full support
- Safari: Full support (minor flexbox differences)
- Mobile browsers: Canvas supported, but sidebar may need adjustment
- IE 11: Not supported (uses modern CSS features)

## Performance Tips

- Keep matrix fontSize at 16px for good balance
- 35ms interval provides smooth animation without CPU strain
- Use `requestAnimationFrame` instead of `setInterval` for advanced scenarios
- Cache canvas state if adding interactive elements
- Test on target hardware (Raspberry Pi, old laptops may struggle)
- Respect `prefers-reduced-motion` for accessibility