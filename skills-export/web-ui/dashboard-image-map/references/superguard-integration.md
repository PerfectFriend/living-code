# Integration with SuperGuard Dashboard

This document describes how to integrate the HTML image map approach with the modern SuperGuard dashboard built using React/Tailwind/shadcn/ui.

## Hybrid Approach

For the SuperGuard system, we recommend a hybrid approach:

1. **Use HTML image map for static navigation**: The left-hand menu with icons (ОХРАНА, Projects, Cameras, etc.) remains as an image map for instant loading and zero JavaScript dependency.

2. **Use modern React dashboard for dynamic content**: The right-hand panel showing metrics, charts, and interactive controls is built with the web-artifacts-builder stack.

## Implementation Example

```html
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>SuperGuard Dashboard</title>
    <style>
        body { margin: 0; padding: 0; background: #000; position: relative; height: 100vh; }
        #image-map-container { position: absolute; left: 0; top: 0; width: 260px; height: 100%; }
        #dashboard-content { position: absolute; left: 260px; top: 0; right: 0; bottom: 0; overflow: auto; padding: 20px; }
        img { display: block; width: 100%; height: auto; }
        .metric-panel {
            position: absolute;
            background: #000011;
            color: #fff;
            font-family: monospace;
            display: flex;
            align-items: center;
            justify-content: center;
            pointer-events: none;
        }
    </style>
</head>
<body>
    <!-- Static navigation via image map -->
    <div id="image-map-container">
        <img src="/grok-menu.jpg" alt="SuperGuard Menu" usemap="#superguard-map" width="260" height="720">
        <map name="superguard-map">
            <!-- Area coordinates would be defined here -->
        </map>
    </div>
    
    <!-- Dynamic React dashboard content -->
    <div id="dashboard-content">
        <!-- This would be replaced by the React app bundle -->
        <div id="root"></div>
    </div>
</body>
</html>
```

## Benefits

- **Instant navigation**: No JavaScript needed to switch between sections
- **Zero layout shift**: Navigation loads immediately
- **Progressive enhancement**: React app loads in background and enhances the experience
- **Fallback**: If JavaScript fails, basic navigation still works

## Coordinates

See `references/px-node-dashboard-values.md` for the exact coordinate values used in the PX Node dashboard, which can be adapted for SuperGuard.