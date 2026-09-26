---
name: html-image-map
description: Create HTML image maps with clickable areas.
---

# HTML Image Map Skill

Create an HTML image map with clickable areas (rectangles) over an image, optionally with overlay panels for metrics.

## Trigger
User provides an image and wants clickable regions that open specific URLs, or needs to overlay informational panels on specific parts of the image.

## Steps
1. **Obtain image dimensions** (width × height in pixels). Ensure the image is accessible via a relative or absolute path.
2. **Define clickable areas**:
   - For each region, decide shape (`rect` is most common).
   - Specify coordinates `x1,y1,x2,y2` (top‑left, bottom‑right) in pixels relative to the image.
   - Assign `href` (URL) and `target="_blank"` if opening in new tab.
   - Add descriptive `alt` text for accessibility.
3. **Write the HTML skeleton**:
   ```html
   <!DOCTYPE html>
   <html lang="ru">
   <head>
       <meta charset="UTF-8">
       <title>Page Title</title>
       <style>
           body { margin:0; padding:0; background:#000; }
           img { display:block; width:100%; height:auto; }
           /* Optional overlay styles */
           .overlay { position:absolute; left:<px>; width:<px>; height:<px>;
                      background:rgba(0,0,0,0.6); color:#0f0; font-family:monospace;
                      font-size:<px>px; display:flex; align-items:center;
                      justify-content:center; pointer-events:none; }
       </style>
   </head>
   <body>
       <img src="path/to/image.jpg" alt="Description" usemap="#map-name"
            width="<image-width>" height="<image-height>">
       <map name="map-name">
           <!-- Area definitions -->
           <area shape="rect" coords="x1,y1,x2,y2" href="URL" target="_blank" alt="Description">
           <!-- Repeat for each area -->
       </map>
       <!-- Optional overlay panels -->
       <div class="overlay" style="top:<px>;">Label</div>
       <!-- Repeat for each overlay -->
   </body>
   </html>
   ```
4. **Save the file** (e.g., `public/index.html`).
5. **Test** by opening the file in a browser or running a local dev server (`npm run dev` if applicable).
6. **Adjust coordinates** if needed, then re‑save and retest.

## Pitfalls
- Forgetting to set `usemap` on the `<img>` tag matching the `<map name>`.
- Using percentages instead of pixel coordinates; image maps require pixels.
- Overlapping areas: the first matching area in the map wins.
- Not accounting for image scaling if width/height attributes differ from actual image size.
- Overlay panels covering clickable areas; set `pointer-events:none` on overlays if they should not block clicks.
- Missing `alt` text reduces accessibility.

## Verification
- Click each area and confirm the correct URL opens.
- Ensure overlays appear in the intended positions and do not interfere with clicks (unless intended).
- Validate HTML with a validator (e.g., W3C) to catch syntax errors.

## References
- See `references/session-2026-08-20.md` for a concrete example from this session.