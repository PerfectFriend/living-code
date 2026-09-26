---
name: superguard-detection-pipeline
description: Fixed detection patterns for SuperGuard YOLO engine.
---

# SuperGuard Detection Pipeline — Fixed (v0.2.0+)

## Overview

Corrected detection pipeline for SuperGuard after August 2026 session. Old `superguard-detection` skill has wrong patterns — **use this one**.

## Core Classes (detection_engine.py)

```python
class YOLODetector:
    """model.track(persist=True) — stable IDs."""
    def detect(self, frame): ...

class ColorFilter:
    """Simple HSV mean over bbox. Empty = 1.0 (pass-through)."""
    def filter(self, frame, bbox) -> float: ...

class ZoneFilter:
    """Normalized [0..1] coords, inclusive bounds. Default cell 5 (3x3 center)."""
    def check(self, frame_shape, bbox) -> bool: ...
    def contains_point(self, cx, cy) -> bool: ...

class DetectionPipeline:
    """YOLO → Class → Zone → Color → Person+Pole → Annotate."""
    def process(self, frame) -> ProcessedFrame: ...
    def _detect_person_pole(self, detections, frame_shape) -> List: ...

class Target:
    """Default: classes=[2,5,7], detect_person_pole=False."""
    classes: Optional[List[int]]
    color_ranges: List[Tuple]
    detect_person_pole: bool = False
    pole_proximity_px: int = 200
    pole_aspect_min: float = 2.0
```

## Critical Bug Fixes (Aug 2026)

| Bug | Fix |
|-----|-----|
| Duplicate COLOR_MAP at end of file overwrote top | Deleted duplicate block |
| ColorFilter: core-crop 60% + erosion = red disappeared | Simple mean, full bbox, no morphology |
| ZoneFilter: pixel-space + int() = edge flicker | Normalized [0..1] inclusive |
| All bboxes green (can't see alarm source) | matches=RED 2px, others=GREEN 1px |
| YOLO no tracking = flickering | model.track(persist=True) |
| S>=100 too strict for red in shadows | S>=60 in COLOR_MAP |

## Person+Pole Detection (No Retrain)

Uses COCO classes already in YOLO:
```python
POLE_CLASSES = [25, 31, 38]  # umbrella, baseball bat, tennis racket
```

Algorithm:
1. Find person (class 0) + stick-like objects
2. Pole within `pole_proximity_px` of person
3. Pole aspect ratio > 2.0
4. Match! Draw line person→pole, label "THIEF"

## Target Parsing

```python
parse_target_text("red car")       # → classes=[2], red ranges
parse_target_text("красная машина") # → classes=[2], red ranges
parse_target_text("person")        # → classes=[0], no color filter
```

## Color Ranges (HSV)

OpenCV HSV: H=0-180, S=0-255, V=0-255

| Color | Range |
|-------|-------|
| Red | [0,60,80]→[10,255,255] + [170,60,80]→[180,255,255] |
| Yellow | [15,60,80]→[40,255,255] |
| Green | [40,60,80]→[85,255,255] |

## Test

```python
t = parse_target_text("red car"); assert t.classes == [2]
z = ZoneFilter(3, 3, 5); assert z.contains_point(0.5, 0.5)
```

## Restart

```bash
kill -HUP $(pgrep -f "uvicorn app.main")
curl localhost:3001/api/v1/system/health
```

## Pitfalls

- Check for duplicate class definitions (was root cause)
- Normalized coords > pixel-space for zones
- track(persist=True) > model() for stability
- S>=60, not S>=100, for color ranges