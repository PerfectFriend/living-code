---
name: frontend-update-workflow
description: Frontend update with cache busting and hard refresh.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [frontend, web development, cache busting, hard refresh, vite, webpack]
---
# Frontend Update Workflow

This skill provides a workflow for updating frontend files (HTML, CSS, JS) in a project with a development server and ensuring that changes are immediately visible to the user by addressing browser caching and server-side caching.

## Problem
When developing frontend applications, users often report that changes they make to files are not reflected in the browser due to:
- Browser caching of HTML/CSS/JS files
- Development server caching (e.g., Vite, Webpack Dev Server)
- Lack of cache-busting mechanisms

## Solution
The workflow includes:
1. **File Update**: Modify the source file as needed.
2. **Cache Busting**: Change a version parameter in the HTML file's references to static assets (e.g., `<img src="/image.jpg?v=1">` increment the `v` value) to force the browser to fetch the new file.
3. **Development Server Notification**: If a development server is running (like Vite), it usually detects file changes automatically. If changes are not picked up, restart the server.
4. **Hard Refresh Instruction**: Instruct the user to perform a hard refresh (Ctrl+Shift+R / Cmd+Shift+R) to bypass browser caching and ensure the latest HTML and assets are loaded.

## Steps

### 1. Update the Source File
Make the necessary changes to the HTML, CSS, or JS file in the project directory.

### 2. Implement Cache Busting
For any static asset referenced in the HTML (images, scripts, stylesheets), include a version query parameter that you increment each time the file changes.
Example:
```html
<!-- Before -->
<img src="/logo.png" alt="Logo">

<!-- After updating logo.png -->
<img src="/logo.png?v=2" alt="Logo">
```
If the file does not already have a version parameter, add one (e.g., `?v=1`) and increment it on subsequent changes.

### 3. Check Development Server
If you are using a development server (e.g., started with `npm run dev`, `vite`, `webpack serve`):
- Most modern dev servers (Vite, Webpack Dev Server) automatically detect file changes and trigger a browser reload via HMR (Hot Module Replacement) or page reload.
- If changes do not appear after a few seconds, try restarting the development server:
  ```bash
  # Stop the server (if running in foreground, use Ctrl+C)
  # Then restart:
  npm run dev
  ```

### 4. Instruct User to Hard Refresh
Always advise the user to perform a hard refresh after changes to ensure they see the latest version:
- **Windows/Linux**: Press `Ctrl + Shift + R`
- **macOS**: Press `Cmd + Shift + R`
This bypasses the browser cache and forces a fresh request for the HTML and all referenced assets.

## Example Workflow for Updating an HTML File

1. Edit `/path/to/project/public/index.html` to change some content or styling.
2. If the file references an image or script, update its version parameter:
   ```html
   <!-- Change -->
   <img src="/grok-menu.jpg?v=45" alt="AI GUARDIAN Menu">
   <!-- To -->
   <img src="/grok-menu.jpg?v=46" alt="AI GUARDIAN Menu">
   ```
3. Save the file.
4. If the development server does not seem to pick up the change, restart it:
   ```bash
   cd /path/to/project
   # If you have a terminal session for the server, restart it there.
   # Otherwise, start a new one:
   npm run dev
   ```
5. Inform the user: "Please perform a hard refresh (Ctrl+Shift+R) to see the changes."

## Verification
After the user performs a hard refresh, they should see the updated content. You can verify by checking the page source or network tab in developer tools to ensure the requested file has the correct version parameter and a 200 status (not 304 Not Modified).

## Pitfalls
- Forgetting to increment the version parameter will result in the browser using the cached version of the asset.
- Assuming that the development server's HMR will always update the page; sometimes a full reload is needed, especially for changes to the HTML file itself.
- Not instructing the user to hard refresh, leading to confusion when changes are not visible due to browser caching.

## Related Skills
- `hermes-agent`: For general Hermes agent usage and configuration.
- Specific project skills (e.g., for a particular web framework) may provide more detailed commands.

## References
- [Vite Guide: Hot Module Replacement](https://vitejs.dev/guide/hmr.html)
- [Webpack Dev Server Documentation](https://webpack.js.org/configuration/dev-server/)
- [Cache Busting Techniques](https://css-tricks.com/strategies-for-cache-busting/)