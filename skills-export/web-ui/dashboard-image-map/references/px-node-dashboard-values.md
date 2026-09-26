# PX Node Dashboard Image Map Values

This file contains the exact coordinate and style values used for the PX Node dashboard image map in the session.

## Image Dimensions
- Width: 1280px
- Height: 720px

## Interactive Areas (Left Menu)
All areas are left-aligned with x1=102, x2=230.

| Area        | y1 (top) | y2 (bottom) | Target        |
|-------------|----------|-------------|---------------|
| Dashboard   | 0        | 50          | /             |
| ОХРАНА      | 55       | 135         | /oxrana       |
| Projects    | 185      | 250         | /sites        |
| Cameras     | 250      | 314         | /cameras      |
| Detectors   | 314      | 379         | /detectors    |
| Executors   | 379      | 444         | /actuators    |
| Alarms      | 444      | 509         | /alarms       |
| Notifiers   | 509      | 574         | /notifiers    |
| System      | 574      | 639         | /system       |

## Metric Panels (Right Column)
All panels have:
- Left: 1108px (5% from right edge of 1280px width)
- Width: 192px
- Height: 72px
- Background: #000011 (very dark blue, nearly black)
- Color: #fff (white)
- Font: monospace
- Font size: 34.992px

| Metric   | Top (px) |
|----------|----------|
| Метрика 2 | 50       |
| Метрика 4 | 194      |
| Метрика 6 | 338      |
| Метрика 8 | 482      |
| Метрика 10| 626      |

## Styling Notes
- The `.metric-panel` class uses `pointer-events: none` to allow clicks to pass through to underlying areas.
- Panels are positioned absolutely within the body.
- Text is centered both vertically and horizontally within each panel using flexbox.