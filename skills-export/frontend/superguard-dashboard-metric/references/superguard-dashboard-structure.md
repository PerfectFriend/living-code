# SuperGuard Dashboard HTML Structure

The dashboard uses an image map for clickable areas and absolutely positioned divs for metric panels.

## Key Elements

1. **Base Image**: `<img src="/grok-menu.jpg?v=XX" usemap="#menu-map">`
   - The `?v=XX` parameter is used for cache busting
   - Image dimensions: 1280x720 pixels

2. **Image Map**: `<map name="menu-map">` with `<area>` elements defining clickable regions
   - Each area has `coords="x1,y1,x2,y2"` defining rectangle boundaries
   - Areas correspond to menu items: Dashboard, ОХРАНА, Projects, Cameras, Detectors, Executors, Alarms, Notifiers, System

3. **Metric Panels**: Absolutely positioned divs with class `metric-panel`
   - Positioned via `left: XXXpx; top: YYpx;` inline styles
   - Sized via `width: WWpx; height: HHpx;` inline styles
   - Contain the metric values (numbers like 2, 4, 6, 8, 10)
   - Styled via CSS in `<style>` section

## CSS Structure

```css
.metric-panel {
    position: absolute;
    height: 62px;
    background: #000011;
    color: #fff;
    font-family: monospace;
    font-size: 32.3px;
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: none;
}

.left-overlay {
    position: absolute;
    left: 102px;
    background: rgba(255,0,0,0.2);
    pointer-events: none;
}
```

## Typical Values (as of latest session)

- Left menu overlays: positioned at `left:102px` with various tops and heights
- Metric column: positioned at `left:1088px` (shifted right by 20px from baseline)
- Panel dimensions: 
  - Upper panels (2,4,6,8): width=119.8px, height=62px
  - Lower panel (10): width=239.6px, height=62px
- Vertical positions:
  - Panel 2: top=72px
  - Panel 4: top=216px
  - Panel 6: top=360px
  - Panel 8: top=504px
  - Panel 10: top=648px