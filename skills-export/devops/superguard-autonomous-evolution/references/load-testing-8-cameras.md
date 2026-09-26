# Load Testing 8 Cameras - Session Reference

## Summary
Completed autonomous evolution cycle for load testing 8 cameras with YOLO11n ONNX detection on SuperGuard core.

## Architecture Changes

### Detection Engine Refactor (Per-Camera Pipelines)
**File**: `superguard_core/services/detection_engine.py`

**Key Changes**:
- Changed from **per-detector** pipelines (keyed by `detector_id`) to **per-camera** pipelines (keyed by `camera_id`)
- Each camera gets its own `DetectionPipeline` with dedicated `asyncio.Queue(maxsize=100)`
- Detector plugin instances shared across cameras via `_detector_plugins: Dict[int, DetectorPlugin]` cache
- Frame processing bypasses Redis serialization (direct queue) - numpy arrays don't serialize through Redis

**Before** (broken):
```python
self.pipelines[detector.id] = pipeline  # One pipeline per detector, multiple cameras
# push_frame() iterated all pipelines, matched camera_id in pipeline.camera_ids
```

**After** (working):
```python
self.pipelines[camera_id] = pipeline  # One pipeline per camera
# push_frame() direct lookup: self.pipelines.get(camera_id)
```

## Load Test Script

**Location**: `/home/thomas/SuperGuard/superguard-core/scripts/load_test.py`

**Features**:
- 8 synthetic camera simulators (configurable resolution, FPS, duration)
- COCO-class synthetic frames (person, car, truck shapes)
- Real-time stats: FPS, detections, CPU, memory
- JSON results export
- Direct frame push to detection engine (bypasses Redis)

**Usage**:
```bash
# Synthetic test
python3 scripts/load_test.py --cameras 8 --width 640 --height 480 --fps 10 --duration 30

# Real RTSP test (after DB config)
python3 scripts/load_test.py --cameras 8 --duration 60 --use-real
```

## Results (30s Synthetic Test)

| Metric | Value |
|--------|-------|
| Duration | 31.2s |
| Cameras | 8 |
| Total Frames | 1,637 |
| Avg Input FPS | 52.5 |
| Total Detections | 0 |
| Avg CPU | 12.2% |
| Avg Memory | 401 MB |

**Note**: 0 detections because synthetic frames (rectangles/circles) don't match COCO classes (person=0, car=2, truck=7, etc.). Need real RTSP streams for meaningful detection metrics.

## Database State (Site 2)

Existing cameras in DB (all linked to Detector 1 = YOLO11n):
- Camera 1: Test Camera (rtsp://admin:SuperGuard2025!@192.168.1.100:554/Streaming/Channels/101)
- Camera 2: Test RTSP Camera (rtsp://wowzaec2demo.streamlock.net/vod/mp4:BigBuckBunny_115k.mp4)
- Camera 3-8: Various Indonesian/Traffic test streams

## Next Steps for Real Load Test

1. **Configure real RTSP credentials** in database for cameras 1-8
2. **Run with `--use-real`** flag
3. **Measure**: YOLO FPS, inference latency, detection counts per class
4. **Optimize**: Batch inference, model optimization (TensorRT/ONNX Runtime), GPU acceleration

## Debugging Insights

### Frame Serialization Issue
- **Problem**: `CameraFrame` with numpy `image` field cannot serialize through Redis streams
- **Solution**: Direct `frame_queue.put_nowait(frame_data)` bypassing event bus entirely
- **Lesson**: For high-throughput frame pipelines, avoid serialization - use in-memory queues

### Pipeline Keying
- **Problem**: Pipeline keyed by `detector_id` couldn't route frames to correct camera
- **Solution**: Key by `camera_id`, share detector plugin instances
- **Lesson**: In multi-camera systems, pipeline = camera, not detector

### Event Bus Consumer Groups
- **Fix**: Unique consumer group per camera: `detection-{site_id}-{camera_id}`
- **Before**: `detection-{site_id}-{detector_id}` caused frame routing conflicts