---
name: vision-enhanced-computer-use
description: Use vision to guide computer_use for precise clicks.
version: 1.0.0
platforms: [macos, windows, linux]
metadata:
  hermes:
    tags: [vision, computer-use, automation, gui, cross-platform]
    category: desktop
    related_skills: [computer-use]
---

# Vision-Enhanced Computer Use

This skill describes how to combine vision model analysis with `computer_use` to achieve precise pixel-level interactions.

## When to Use

Use this skill when:
- The `computer_use` accessibility tree (SOM mode) does not provide reliable element indices for the target UI element.
- You need pixel-perfect positioning (e.g., for creating image maps, measuring exact distances, or working with custom UI elements).
- The target element is not well-represented in the accessibility tree (common in custom-drawn UIs, games, or specialized applications).

## Workflow

### Step 1: Capture the Screen

Start by capturing the screen in either `som` or `vision` mode. Use `som` if you also want to see the accessibility tree for context.

```python
capture_result = computer_use(action='capture', mode='som')
# or
capture_result = computer_use(action='capture', mode='vision')
```

The response includes a screenshot (as base64 or saved to a file, depending on how you handle it).

### Step 2: Analyze with a Vision Model

Send the captured image to a vision model with a prompt asking for the precise coordinates of the target element.

Example prompt for getting a bounding box:
```
"Return the bounding box coordinates for the [element name] as [x_min, y_min, x_max, y_max] in percentages of the image width and height, where (0%,0%) is top-left."
```

Or for a single point (e.g., the center of a button):
```
"Return the center point coordinates for the [element name] as [x, y] in percentages of the image width and height, where (0%,0%) is top-left."
```

You can use any vision model available to you (e.g., `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning`).

### Step 3: Convert Percentages to Pixels (if needed)

If the vision model returns percentages, convert them to pixel coordinates based on the captured image dimensions.

```python
# Assuming capture_result contains the image dimensions or you know them from the capture
width = capture_result['width']  # in pixels
height = capture_result['height'] # in pixels

# If the vision model returned [x_min_p, y_min_p, x_max_p, y_max_p] in percentages:
x1 = int(round(x_min_p * width / 100.0))
y1 = int(round(y_min_p * height / 100.0))
x2 = int(round(x_max_p * width / 100.0))
y2 = int(round(y_max_p * height / 100.0))
```

### Step 4: Perform the Action with Precise Coordinates

Use the pixel coordinates with `computer_use` actions that accept `coordinate`.

For a click:
```python
computer_use(action='click', coordinate=[x1, y1], capture_after=True)
```

For dragging from one point to another:
```python
computer_use(action='drag', from_coordinate=[x1, y1], to_coordinate=[x2, y2])
```

### Step 5: Verify (Optional but Recommended)

After the action, re-capture the screen to verify the intended effect occurred.

## Object-Fit Cover Mapping (Critical for Image Coordinates)

When mapping source image coordinates (e.g., from GIMP, Photoshop, or a design comp) to rendered positions where the image uses `object-fit: cover`, you must account for the cropping that occurs. The browser computes a `content` rect that preserves the image's aspect ratio while filling the container.

**Aspect ratio constants:**

- `naturalAspect = naturalWidth / naturalHeight` (the source image's aspect ratio)
- `containerAspect = containerWidth / containerHeight` (the viewport's aspect ratio)

**Compute the `content` rect:**

1. If `containerAspect > naturalAspect` (viewport wider than image):
   - Image fits by height → `contentH = containerHeight`
   - `contentW = contentH * naturalAspect`
   - `contentX = containerLeft + (containerWidth - contentW) / 2` (center horizontally)
   - `contentY = containerTop` (top-aligned)

2. If `containerAspect <= naturalAspect` (viewport taller or equal):
   - Image fits by width → `contentW = containerWidth`
   - `contentH = contentW / naturalAspect`
   - `contentX = containerLeft` (left-aligned)
   - `contentY = containerTop + (containerHeight - contentH) / 2` (center vertically)

**Map source coordinates to rendered positions:**

```
renderedLeft = contentX + contentW * (srcX / naturalWidth)
renderedTop  = contentY + contentH * (srcY / naturalHeight)
renderedW    = contentW * (srcW / naturalWidth)
renderedH    = contentH * (srcH / naturalHeight)
```

**Example (this session's Login fields, source 1152x768, naturalAspect=1.5):**

- Username: srcX=525, srcY=415, srcW=200, srcH=30
- If viewport is 1920x1080 (aspect=1.78 > 1.5):
  - contentH=1080, contentW=1080*1.5=1620, contentX=(1920-1620)/2=150, contentY=0
  - renderedLeft = 150 + 1620 * (525/1152) ≈ 150 + 735 = 885
  - renderedTop  = 0 + 1080 * (415/768) ≈ 583
  - renderedW    = 1620 * (200/1152) ≈ 281
  - renderedH    = 1080 * (30/768) ≈ 42



## Example: Creating an Image Map for a Navigation Panel

This session's concrete example:

1. Captured the screen of the AI GUARDIAN dashboard.
2. Used the vision model `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` to get the bounding box for each of the seven menu items in the left navigation panel as percentages.
3. Converted the percentages to pixel coordinates based on the image dimensions (1280x720).
4. Created an HTML image map with `<area>` elements using those coordinates.

The vision model returned the following percentages for the seven items (in order: Projects, Cameras, Detectors, Executors, Alarms, Notifiers, System):

- Projects: [8, 22, 18, 28]
- Cameras: [8, 28, 18, 34]
- Detectors: [8, 34, 18, 40]
- Executors: [8, 40, 18, 46]
- Alarms: [8, 46, 18, 52]
- Notifiers: [8, 52, 18, 58]
- System: [8, 58, 18, 64]

Converted to pixels (1280x720):
- Projects: (102, 158, 230, 202)
- Cameras: (102, 202, 230, 245)
- Detectors: (102, 245, 230, 288)
- Executors: (102, 288, 230, 331)
- Alarms: (102, 331, 230, 374)
- Notifiers: (102, 374, 230, 418)
- System: (102, 418, 230, 461)

These coordinates were used to create the image map in `/home/thomas/SuperGuard/web-dashboard/public/index.html`.

## References

- See `references/session-example.md` for the detailed transcript of this session's vision-guided coordinate extraction and image map creation.
- See `references/vision-model-prompt.txt` for the exact prompt used with the vision model.

## Templates

- See `templates/image-map-template.html` for a reusable HTML image map template that you can adapt for your own use.

## Scripts

- See `scripts/convert-percentages-to-pixels.py` for a helper script to convert vision model percentage outputs to pixel coordinates given image dimensions.

## Safety

- Follow all safety guidelines from the `computer_use` skill.
- Do not use this technique to interact with permission dialogs, password prompts, payment UI, or anything the user did not explicitly ask for.