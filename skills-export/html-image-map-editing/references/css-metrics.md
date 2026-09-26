# CSS Metrics for Image Map Overlays

## Typical Values for Metric Panels
- Position: absolute
- Left: 1108px (5% from right edge of 1280px image)
- Width: 192px (15% of image width)
- Height: 72px (1/10 of image height)
- Background: rgba(0,0,0,0.6)
- Color: #0f0 (green)
- Font-family: monospace
- Font-size: 34.992px (adjustable based on preference)
- Display: flex
- Align-items: center
- Justify-content: center
- Pointer-events: none

## Adjustment Patterns
- Move vertically: adjust top value
- Move horizontally: adjust left value
- Change width: modify width property
- Change height: modify height property
- Change font size: multiply current size by factor (e.g., *0.9 for 10% reduction)
- Adjust opacity: change alpha in rgba(0,0,0,0.6)

## Common Adjustments from Session
- Initial font size: 48px → reduced by 10% twice and moved down 5px then up 5px
- Final position: top values for metrics 2,4,6,8,10: 25px, 169px, 313px, 457px, 601px
- Final font size: 34.992px
- Column position: left: 1108px