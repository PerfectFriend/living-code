---
name: vision-ui-mapping
description: Map UI from screenshots via vision to HTML.
version: 1.0
---
Use when you need to extract coordinates of UI elements from a screenshot or image using a vision model and create interactive HTML elements (e.g., image map) with overlays.

## Steps

1. Obtain the source image (screenshot or UI mockup).
2. Use a vision model (e.g., nemotron-3-nano-omni-30b-a3b-reasoning) to describe the layout and request bounding boxes for each interactive element in percentages or pixels.
3. Convert percentages to pixel coordinates based on known image dimensions.
4. Generate an HTML `<img>` with `usemap` and `<map>` containing `<area>` tags for each element.
5. Optionally, add JavaScript to show overlays or modals on click.
6. Test the generated HTML in a browser to verify clickable areas match visual elements.
7. Adjust coordinates if needed, iterating with vision model feedback.

## Pitfalls

- Vision model may return coordinates in different formats (percentages vs pixels). Clarify units.
- Overlapping areas can occur if height/width not adjusted; ensure non-overlapping mappings unless intentional.
- When adding extra UI elements (like headers), recalculate coordinates to avoid shifting existing maps.
- Always verify image dimensions before conversion.

## Example

See `references/vision-ui-mapping-example.md` for a sample workflow using the AI GUARDIAN menu.

## References

- `references/vision-ui-mapping-example.md` – detailed session notes.