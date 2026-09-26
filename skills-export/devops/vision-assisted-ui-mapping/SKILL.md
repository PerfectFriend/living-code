---
name: vision-assisted-ui-mapping
description: Make HTML image maps from reference images with vision.
category: devops
---

# Vision-Assisted UI Mapping

Create clickable HTML image maps from a reference image using vision model coordinates, iteratively refining based on user feedback.

## When to Use
User provides a reference image (screenshot, mockup) and wants an HTML `<map>` with `<area>` elements corresponding to UI buttons or regions, with precise pixel coordinates. Also used when adjusting layout per user feedback (moving, resizing, adding/removing areas).

## Workflow
1. Load the reference image with `vision_analyze` to obtain coordinates for UI elements.
   - Ask vision model to return bounding boxes (x1,y1,x2,y2) for each element.
   - If model does not support bounding boxes, request center points and approximate size, then compute boxes.
2. Draft initial HTML file with `<img usemap>` and `<map>` containing `<area shape="rect" coords="x1,y1,x2,y2" href="..." target="_blank" alt="...">`.
3. Place the HTML in the project's public directory (or as instructed).
4. Test by opening the file in a browser or running a dev server.
5. Collect user feedback on:
   - Missing or extra areas.
   - Incorrect coordinates (offset, size).
   - Desired order or grouping.
6. Apply corrections:
   - Adjust coordinates by adding/subtracting pixels as directed.
   - Insert new `<area>` elements for new buttons.
   - Remove obsolete `<area>` elements.
   - Ensure no overlapping unless intentional.
7. If user requests thickness changes, adjust `coords` to change height/width accordingly.
8. Copy updated file to any required locations (e.g., project root) for consistency.
9. Verify final result by spot-checking a few areas.

## Pitfalls
- Assuming the vision model returns coordinates in the same scale as the displayed image; always verify by checking a known dimension.
- Forgetting to update both the public copy and the root copy when the project expects both.
- Overlapping areas causing unintended navigation; leave small gaps or use explicit ordering.
- Using `target="_blank"` when the user wants same-tab navigation; adjust per instruction.
- Leaving stale CSS or JS that affects the map; keep HTML minimal unless otherwise required.

## References
- See `references/vision-coordinates.md` for tips on querying vision model for boxes.
- See `templates/imagemap-template.html` for a starter HTML skeleton.