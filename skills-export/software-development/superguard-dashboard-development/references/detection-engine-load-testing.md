# SuperGuard Detection Engine Load Testing Patterns

## Overview
Refactored detection engine to use **per-camera pipelines** (1 detector process per camera) instead of shared pipeline. Validated via load tests with 8 cameras.

## Load Test Script
**Location**: `/home/thomas/SuperGuard/superguard-core/scripts/load_test.py`

### Usage
```bash
# Synthetic frames (8 cameras, 10 FPS each, 30s)
cd /home/thomas/SuperGuard/superguard-core
timeout 120 python3 -c "
import asyncio, sys
sys.path.insert(0, '.')
from scripts.load_test import run_load_test
asyncio.run(run_load_test(
    site_id=2,
    num_cameras=8,
    width=640, height=480, fps=10.0, duration=30,
    use_real_streams=False
))
"

# Real video file (1 camera, local file)
timeout 120 python3 -c "
import asyncio, sys
sys.path.insert(0, '.')
from scripts.load_test import run_load_test
asyncio.run(run_load_test(
    site_id=2,
    num_cameras=1,
    width=640, height=480, fps=10.0, duration=60,
    use_real_streams=True,
    camera_ids=[8]  # Traffic Test Video (/tmp/traffic_test.mp4)
))
"
```

## Architecture (Post-Refactor)

### Before (Shared Pipeline)
- 1 DetectionEngine process handling ALL cameras
- Single consumer group for all camera frames
- Bottleneck at high camera counts

### After (Per-Camera Pipeline)
- **CameraManager** starts 1 `RtspReader` per camera
- **DetectionEngine** starts 1 `DetectionPipeline` per (camera, detector) pair
- Each pipeline has its own Redis consumer group: `detection-{site_id}-{camera_id}`
- Independent backpressure, failure isolation, scaling

### Key Classes
```
CameraManager (per site)
  └── RtspReader (per camera) → publishes to Redis stream: camera.frames:{camera_id}

DetectionEngine (per site)
  └── DetectionPipeline (per camera × detector)
        ├── Consumes from camera.frames:{camera_id} with group detection-{site_id}-{camera_id}
        ├── Runs YOLO ONNX inference (CPUExecutionProvider)
        ├── Publishes detections to detections:{site_id}
        └── Auto-restarts on frame read failure (reconnect logic)
```

## Load Test Results (2026-08-20)

| Config | Duration | Cameras | Total Frames | Avg FPS | Memory | CPU |
|--------|----------|---------|--------------|---------|--------|-----|
| Synthetic | 30s | 8 | 925 | 30.4 agg (3.8/cam) | 370 MB | 0.4% |
| Real video | 61s | 1 | 490 | 8.0 | 355 MB | 0.8% |

## Critical Finding: Night Video Detection Failure

**Test video**: `/tmp/traffic_test.mp4` (Indonesian traffic cam recording)
- Mean pixel: **~15** (extremely dark night footage)
- YOLO11n ONNX: **0 detections** at default confidence (0.25)
- Brightened frame (×3, +50): mean **82.7** → detects "person" at **0.27 confidence**

### Implication
- Night/low-light cams need **preprocessing** (brightness/contrast) before inference
- Or **night-trained model** / lower confidence threshold (0.15)
- Current architecture supports per-camera preprocessing in `DetectionPipeline`

## Redis Consumer Errors (Known)
```
Consumer error: Timeout reading from localhost:6379
```
- Occurs when pipeline restarts but consumer group still has pending claims
- Benign — new reader takes over after reconnect
- Fix: implement graceful consumer group cleanup on pipeline stop

## Verification Commands
```bash
# Check detection engine is running
ps aux | grep -E "(detection_engine|camera_manager)"

# Redis stream inspection
redis-cli XINFO STREAM camera.frames:8
redis-cli XINFO GROUPS camera.frames:8
redis-cli XREADGROUP GROUP detection-2-8 consumer-1 COUNT 1 STREAMS camera.frames:8 \>

# View load test results
cat /home/thomas/SuperGuard/superguard-core/load_test_results_*.json
```