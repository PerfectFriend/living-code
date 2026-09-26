# Vision UI Mapping Example: AI GUARDIAN Menu

This reference documents the session where we used the nemotron-3-nano-omni-30b-a3b-reasoning vision model to map UI elements from a screenshot and generate an interactive HTML image map.

## Session Summary

- **Goal**: Create a clickable HTML map of the left navigation panel in the AI GUARDIAN dashboard screenshot.
- **Image**: `/home/thomas/Downloads/grok-image-b4aea689-a165-4976-b1c1-9bce2597956e.jpg` (1280x720)
- **Vision Model**: nvidia/nemotron-3-nano-omni-30b-a3b-reasoning
- **Process**:
  1. Asked the vision model to identify the main title and then to provide bounding boxes for seven menu items in percentages.
  2. Received bounding boxes as percentages: [x_min, y_min, x_max, y_max] for each item.
  3. Converted percentages to pixel coordinates (width=1280, height=720).
  4. Created an HTML image map with `<area>` tags for each menu item.
  5. Added JavaScript overlays to show object lists and controls on click.
  6. Iterated based on user feedback: doubled vertical size of cells, added extra "ОХРАНА" button above Projects and a wide "Dashboard" button in the top middle.
  7. Final HTML is at `/home/thomas/SuperGuard/web-dashboard/public/index.html`.

## Key Learnings

- The vision model can accurately identify UI elements and provide relative coordinates when prompted clearly.
- Converting percentages to pixel coordinates requires knowing the exact image dimensions.
- When adding extra UI elements, recalculate all coordinates to maintain correct positioning.
- Using sequential doubling with no gap ensures non-overlapping areas when increasing cell height.
- The `<map>` and `<area>` approach works well for static images; for dynamic UIs consider other methods.

## Final Coordinates (after doubling height and adding extra buttons)

All coordinates in pixels (x1,y1,x2,y2):

- ОХРАНА: 102,70,230,158
- Dashboard: 200,10,1080,70
- Projects: 102,158,230,246
- Cameras: 102,246,230,332
- Detectors: 102,332,230,418
- Executors: 102,418,230,504
- Alarms: 102,504,230,590
- Notifiers: 102,590,230,678
- System: 102,678,230,764

## Resulting HTML

See the skill's main directory for the generated `index.html` (or check the references for a copy).

## References

- Original image: grok-image-b4aea689-a165-4976-b1c1-9bce2597956e.jpg
- Vision model responses: see session tool calls for `execute_code` with vision model prompts.