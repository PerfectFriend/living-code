# SuperGuard Detection Engine — Bug Fixes Session (August 24, 2026)

## Session Context

User reported: "red car configured, but alarms trigger chaotically regardless of color, all boxes drawn green." Found that `detection_engine.py` was broken during rewrite from legacy code. Legacy code lives at: `/home/thomas/LivingCode/CompleteProjects/superguard_20260816_232832/superguard/` (proven working v1).

## Root Causes Found

### 1. Duplicate Constants Block (CRITICAL)
**File had TWO definitions of COLOR_MAP/CLASS_MAP/parse_target_text:**
- Lines 51-99: My new fix (S=60, correct red ranges [0,60,80])
- Lines 1143-1192: Old duplicate (S=100, wrong red ranges [0,100,100])
- File executed top-to-bottom → old one overwrote new at import time

**Detection**: `parse_target_text('red car')` returned `([0, 100, 100], ...)` instead of `([0, 60, 80], ...)`

**Fix**: Deleted lines 1122-1192 (import re, VEHICLE_CLASSES, CLASS_MAP, COLOR_MAP, VEHICLE_CLASSES_SET, parse_target_text duplicate block)

### 2. ColorFilter Too Aggressive
```python
# OLD (broken):
CORE_FRACTION = 0.6  # Cropped to center 60% of bbox
MORPH_OPEN kernel (3,3)  # Eroded small matches
lower[1] = max(int(lower[1]), 80)  # S >= 80 clamp

# NEW (working):
# No core-fraction crop — full bbox
# No morphology — simple mean
# S >= 60 built into COLOR_MAP ranges (no post-clamp)
# Empty ranges → return 1.0 (pass-through)
```

### 3. ZoneFilter Pixel-Space Math
```python
# OLD (broken):
col = int(cx / cell_w)  # int() truncation → 0.33 becomes 0
row = int(cy / cell_h)
target_cell = row * self.cols + col + 1

# NEW (working):
cx = ((x1 + x2) / 2) / w  # normalized [0..1]
cy = ((y1 + y2) / 2) / h
# contains_point() with inclusive bounds
```

### 4. YOLO Without Tracking
```python
# OLD (broken):
results = self.model(frame, conf=self.conf, imgsz=self.imgsz)
# Every frame = new detection, no IDs, flickering

# NEW (working):
results = self.model.track(frame, persist=True, verbose=False, conf=self.conf, imgsz=self.imgsz)
# Stable track IDs across frames
```

### 5. All Bounding Boxes Green
```python
# OLD: everything drawn green
cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)

# NEW: matches RED, others GREEN
# others: green 1px, label "class conf c=XX%"
# matches: red 2px, label "MATCH class conf c=XX%" (or "THIEF" for pole_match)
```

## Person+Pole Detection (New Feature)

**Goal**: Detect cable thieves with long poles (кусачки на 4м штанге)

**Approach**: No YOLO retraining needed — use existing COCO classes
```python
POLE_CLASSES = [25, 31, 38]  # umbrella, baseball bat, tennis racket
```

**Parameters in Target**:
- `detect_person_pole: bool = False` — enable in camera target config
- `pole_proximity_px: int = 200` — max pixel distance person↔pole
- `pole_aspect_min: float = 2.0` — pole bbox must be 2x longer than wide

**Algorithm**:
```python
def _detect_person_pole(self, detections, frame_shape):
    persons = [d for d in detections if d['class'] == 0]
    poles = [d for d in detections if d['class'] in self.target.POLE_CLASSES]
    for person in persons:
        p_cx, p_cy = center(person['bbox'])
        for pole in poles:
            pole_cx, pole_cy = center(pole['bbox'])
            dist = sqrt((p_cx - pole_cx)**2 + (p_cy - pole_cy)**2)
            if dist > self.target.pole_proximity_px: continue
            pw, ph = width(pole['bbox']), height(pole['bbox'])
            aspect = max(ph, pw) / (min(ph, pw) + 1e-6)
            if aspect < self.target.pole_aspect_min: continue
            # MATCH! person + pole combo
            return {**person, 'pole_match': True, 'pole_bbox': pole['bbox'], ...}
    return []
```

**Visual on annotated frame**: Red rectangle on person, red line connecting to pole, "THIEF" label

## Target Text Parsing

```python
# Word lookup in CLASS_MAP (COCO classes) and COLOR_MAP (HSV ranges)
parse_target_text("red car")       # → Target(classes=[2], color_ranges=red_ranges)
parse_target_text("красная машина") # → Target(classes=[2], color_ranges=red_ranges)
parse_target_text("person")        # → Target(classes=[0], color_ranges=[])
parse_target_text("yellow")        # → Target(classes=[2,5,7], color_ranges=yellow_range)  # vehicles default
```

**CLASS_MAP includes**: person, bicycle, car, motorcycle, bus, truck + Russian equivalents (машина, человек, etc.)

## CLASS_MAP (Full)

```python
CLASS_MAP = {
    "person": 0, "people": 0, "human": 0, "pedestrian": 0,
    "человек": 0, "люди": 0, "мужчина": 0, "женщина": 0,
    "bicycle": 1, "bike": 1, "cycle": 1, "велосипед": 1, "велик": 1,
    "car": 2, "auto": 2, "vehicle": 2, "automobile": 2,
    "машина": 2, "авто": 2, "автомобиль": 2, "тачка": 2,
    "motorcycle": 3, "moto": 3, "motorbike": 3, "мотоцикл": 3, "мото": 3,
    "airplane": 4, "plane": 4, "самолет": 4, "самолёт": 4,
    "bus": 5, "coach": 5, "автобус": 5,
    "train": 6, "railway": 6, "поезд": 6,
    "truck": 7, "lorry": 7, "van": 7, "pickup": 7,
    "грузовик": 7, "фургон": 7, "фура": 7,
    "boat": 8, "ship": 8, "лодка": 8, "корабль": 8,
}
```

## COLOR_MAP (Full)

```python
COLOR_MAP = {
    "red":     [([0, 60, 80], [10, 255, 255]), ([170, 60, 80], [180, 255, 255])],
    "красный": [([0, 60, 80], [10, 255, 255]), ([170, 60, 80], [180, 255, 255])],
    "красная": [([0, 60, 80], [10, 255, 255]), ([170, 60, 80], [180, 255, 255])],
    "красное": [([0, 60, 80], [10, 255, 255]), ([170, 60, 80], [180, 255, 255])],
    "yellow":  [([15, 60, 80], [40, 255, 255])],
    "желтый":  [([15, 60, 80], [40, 255, 255])],
    "жёлтый":  [([15, 60, 80], [40, 255, 255])],
    "желтая":  [([15, 60, 80], [40, 255, 255])],
    "жёлтая":  [([15, 60, 80], [40, 255, 255])],
    "green":   [([40, 60, 80], [85, 255, 255])],
    "зеленый": [([40, 60, 80], [85, 255, 255])],
    "зелёный": [([40, 60, 80], [85, 255, 255])],
    "blue":    [([100, 60, 80], [130, 255, 255])],
    "синий":   [([100, 60, 80], [130, 255, 255])],
    "синяя":   [([100, 60, 80], [130, 255, 255])],
    "white":   [([0, 0, 200], [180, 40, 255])],
    "белый":   [([0, 0, 200], [180, 40, 255])],
    "белая":   [([0, 0, 200], [180, 40, 255])],
    "black":   [([0, 0, 0], [180, 255, 50])],
    "черный":  [([0, 0, 0], [180, 255, 50])],
    "чёрный":  [([0, 0, 0], [180, 255, 50])],
    "gray":    [([0, 0, 50], [180, 40, 200])],
    "grey":    [([0, 0, 50], [180, 40, 200])],
    "серый":   [([0, 0, 50], [180, 40, 200])],
    "orange":  [([10, 60, 80], [25, 255, 255])],
    "cyan":    [([85, 60, 80], [100, 255, 255])],
    "purple":  [([130, 60, 80], [150, 255, 255])],
    "pink":    [([150, 60, 80], [170, 255, 255])],
    "brown":   [([10, 60, 40], [20, 255, 150])],
}
```

## Testing Results (All Pass)

```
$ python3 -c "from app.services.detection_engine import *; ..."

TEST 1 red car: classes=[2], color_ranges=[([0, 60, 80], [10, 255, 255]), ...]
TEST 2 красная машина: classes=[2], color_ranges=2
TEST 3 red: classes=[2, 5, 7] (vehicles default)
TEST 4 zone 3x3 cell5: row=2, col=2, center=True, corner=False
TEST 5 ColorFilter(None): ranges=[] (pass-through)
TEST 6 ColorFilter(red): 2 ranges configured
ALL TESTS PASS
```

## Files Modified

| File | Changes |
|------|---------|
| `superguard-api/app/services/detection_engine.py` | Complete rewrite of ColorFilter, ZoneFilter, YOLODetector, Target, parse_target_text. Added POLE_CLASSES, person+pole detection. Deleted duplicate constants block (lines 1122-1192). |
| `.bak_pre_port` | Backup of pre-fix version for rollback if needed |

## Related

- Person+Pole detection: `detect_person_pole=True` in camera target config (via API)
- Retrain approach: separate task (collect 100-200 real thief images, label, `yolo train`)