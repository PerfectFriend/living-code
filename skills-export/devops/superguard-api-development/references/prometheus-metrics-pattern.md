# Prometheus Metrics Integration Pattern for FastAPI Services

## Overview
Standardized approach for exposing Prometheus metrics from SuperGuard API services.

## Metrics Module Structure (app/services/metrics.py)

### Metric Categories
1. **HTTP** - request count, duration by endpoint/method/status
2. **Detection** - detections by class/camera, confidence histograms
3. **Alarms** - count by state/camera, duration, active gauge
4. **Actuators** - commands by id/action/success, state, online, latency
5. **Cameras** - online, stream latency, frames processed
6. **Detection Engine** - running state, cycle duration
7. **System** - uptime, memory (rss/vms/available/total), CPU %
8. **Database** - connections, query duration by type
9. **Redis** - connection, pub/sub messages by channel/direction
10. **Telegram** - messages sent by type, callbacks by type
11. **WebSocket** - connections by site, messages by type/direction

### Key Functions
```python
# Recording helpers
record_http_request(method, endpoint, status_code, duration)
record_detection(class_name, camera_id, confidence)
record_alarm(state, camera_id, detection_class, duration?)
record_actuator_command(actuator_id, action, success, latency?)
record_camera_frame(camera_id)
record_detection_cycle(camera_id, duration)
record_telegram_message(type)
record_telegram_callback(type)
record_db_query(type, duration)
record_redis_pubsub(channel, direction)

# State setters
set_actuator_state(id, name, is_on?)
set_actuator_online(id, name, online)
set_camera_online(id, name, online)
set_detection_engine_running(running)
set_ws_connections(site_id, count)
set_system_uptime(uptime)
set_redis_connected(connected)

# Endpoint
metrics_endpoint() -> Response  # Returns prometheus client output
```

## FastAPI Integration (app/main.py)

### 1. Add metrics endpoint
```python
from app.services.metrics import metrics_endpoint

@app.get("/metrics")
async def metrics():
    return metrics_endpoint()
```

### 2. HTTP middleware for request metrics
```python
@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    elapsed = time.time() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}s"
    record_http_request(request.method, request.url.path, response.status_code, elapsed)
    return response
```

### 3. Background system metrics collector
```python
async def collect_system_metrics():
    import psutil
    process = psutil.Process()
    while True:
        set_system_uptime(time.time() - app.state.start_time)
        mem = process.memory_info()
        system_memory_bytes.labels(type='rss').set(mem.rss)
        system_memory_bytes.labels(type='vms').set(mem.vms)
        system_cpu_percent.set(process.cpu_percent())
        sys_mem = psutil.virtual_memory()
        system_memory_bytes.labels(type='available').set(sys_mem.available)
        system_memory_bytes.labels(type='total').set(sys_mem.total)
        await asyncio.sleep(30)

app.state.system_metrics_task = asyncio.create_task(collect_system_metrics())
```

## Detection Engine Integration (app/services/detection_engine.py)

### Start/Stop
```python
def start(self):
    self._running = True
    self._task = asyncio.create_task(self._run_loop_async())
    set_detection_engine_running(True)

def stop(self):
    self._running = False
    if self._task: self._task.cancel()
    set_detection_engine_running(False)
```

### Per-Frame Recording
```python
start_time = time.time()
processed = state.pipeline.process(frame)
detection_duration = time.time() - start_time

record_camera_frame(camera.id)
record_detection_cycle(camera.id, detection_duration)
for det in processed.all_detections:
    record_detection(det['class_name'], camera.id, det['conf'])
```

### Alarm Lifecycle
```python
# On trigger
record_alarm('triggered', camera.id, detection_class)

# On resolve (auto or manual)
record_alarm('resolved', camera.id, detection_class)
```

## Dependencies
```bash
pip install prometheus-client psutil
```

## Grafana Dashboard Recommendations
- **System**: Uptime, CPU, Memory (RSS/VMS/Available/Total)
- **HTTP**: Request rate by endpoint, p95/p99 latency, error rate
- **Detection**: Detections/sec by class, confidence distribution, cycle time
- **Alarms**: Active alarms gauge, alarm rate by state, resolution time
- **Actuators**: Command success rate, latency p95, online status
- **Cameras**: Online count, frames processed/sec, stream latency
- **Telegram**: Messages sent/sec, callback rate by type
- **WebSocket**: Connections by site, message throughput