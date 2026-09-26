# Autonomous Evolution Phase 1 - Implementation Patterns

## Overview
Patterns and techniques discovered during Phase 1 (Steps 1-8) of the SuperGuard autonomous evolution cycle, covering core infrastructure integration: SSL fixes, MediaMTX, Telegram bot, notification rules, and real-time dashboard.

---

## 1. Camera SSL Configuration Pattern

### Problem
Camera streams failing with `SSL: CERTIFICATE_VERIFY_FAILED` due to expired/self-signed certificates.

### Solution
Added `verify_ssl` field to CameraConfig with environment variable override:

```python
# In camera plugin (rtsp.py, hls.py)
verify_ssl_env = os.environ.get(f'SG_CAMERA{camera_id}_VERIFY_SSL', 'True')
verify_ssl = verify_ssl_env.lower() == 'true'

# Pass to ffmpeg/connection
if not verify_ssl:
    # For RTSP: use -rtsp_transport tcp and disable SSL verify
    # For HLS: pass verify=False to aiohttp
```

### Environment Variable Pattern
```
SG_CAMERA1_VERIFY_SSL=False
SG_CAMERA2_VERIFY_SSL=False
```

---

## 2. MediaMTX Integration Pattern

### Client Architecture
```python
# superguard_core/services/mediamtx_client.py
class MediaMTXClient:
    def __init__(self, base_url: str = "http://localhost:9997"):
        self.base_url = base_url
        self.api_url = f"{base_url}/v3/"
    
    async def create_path(self, path: MediaMTXPath) -> bool:
        # POST /v3/paths/add with path config
        
    async def delete_path(self, name: str) -> bool:
        # DELETE /v3/paths/remove/{name}
        
    async def get_path_stats(self, name: str) -> dict:
        # GET /v3/paths/get/{name}
```

### Integration in main.py
```python
# In lifespan:
mediamtx_client = MediaMTXClient(settings.mediamtx_api_url)
recording_service.set_mediamtx_url(settings.mediamtx_api_url)
app.state.mediamtx_client = mediamtx_client

# On shutdown:
await mediamtx_client.close()
```

### API Routes Pattern (no prefix duplication)
```python
# In route file: router = APIRouter(tags=["MediaMTX"])  # NO prefix
# In main.py: app.include_router(mediamtx.router, prefix="/sites/{site_id}/mediamtx")
```

---

## 3. Telegram Bot Service Wrapper Pattern

### Service Wrapper Architecture
```python
# superguard_core/services/telegram_bot_service.py
class TelegramBotService:
    def __init__(self, config: TelegramBotConfig, 
                 event_bus, camera_manager, alarm_engine, actuator_engine, plugin_manager):
        self.config = config
        # Inject core services for bot to use
        
    async def start(self):
        # Add superguard_light2 to sys.path
        # Import and initialize SuperGuardTelethonBot
        # Inject core services into bot instance
        
    async def send_alarm_notification(self, alarm_id, message, image_bytes):
        # Use bot's telethon client to send
```

### Path Setup for External Package
```python
LIGHT2_PATH = Path(__file__).parent.parent.parent / "superguard_light2"
if str(LIGHT2_PATH) not in sys.path:
    sys.path.insert(0, str(LIGHT2_PATH))
```

### Configuration from Settings + Env
```python
tg_config = TelegramBotConfig(
    api_id=int(os.environ.get("TELEGRAM_API_ID", 0)),
    api_hash=os.environ.get("TELEGRAM_API_HASH", ""),
    bot_token=settings.telegram_bot_token,
    chat_id=int(settings.telegram_chat_id),
)
```

---

## 4. Notification Rules CRUD Pattern

### Route Structure
```python
# router = APIRouter(tags=["notification-rules"])  # NO prefix
# In main.py: prefix="/sites/{site_id}/notification-rules"

# Models with site_id path parameter
class NotificationRuleCreate(BaseModel):
    name: str
    trigger: str
    notifier: str
    # ... site_id comes from path, not body

@router.post("")
async def create_rule(site_id: int, rule: NotificationRuleCreate, ...):
```

### Database Integration
```python
# Uses existing NotificationRule model from core.database
# Session factory pattern:
factory = get_session_factory()
async with factory() as session:
    # CRUD operations
```

---

## 5. Real-time Dashboard Pattern

### Dashboard HTML Structure
```html
<!-- Single-page dark theme dashboard -->
<div class="app">
    <header>...</header>
    <main>
        <section>...</section>  <!-- Main content: stats, cameras, alarms -->
        <aside>...</aside>      <!-- Sidebar: activity, health, actions -->
    </main>
</div>
```

### WebSocket Connection Manager
```python
# In dashboard.py routes
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, List[WebSocket]] = {}
    
    async def connect(self, site_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(site_id, []).append(websocket)
    
    async def broadcast(self, site_id: int, message: dict):
        # Send to all connections for site
        # Clean up disconnected
```

### WebSocket Endpoint with Token Auth
```python
@router.websocket("/ws")
async def dashboard_websocket(websocket: WebSocket, site_id: int, token: str = Query(...)):
    # Verify JWT token
    payload = verify_token(token)
    await manager.connect(site_id, websocket)
    # Handle messages
```

### Broadcast Functions for Services
```python
# Called from alarm_engine, camera_manager, detection_engine
async def broadcast_alarm_created(site_id: int, alarm: dict):
    await manager.broadcast(site_id, {"type": "alarm_created", "alarm": alarm})

async def broadcast_camera_update(site_id: int, camera_id: int, data: dict):
    await manager.broadcast(site_id, {"type": "camera_status", "camera_id": camera_id, "data": data})
```

### Dashboard Serving
```python
@router.get("", response_class=FileResponse)
async def dashboard_html(site_id: int):
    dashboard_path = os.path.join(os.path.dirname(__file__), "..", "..", "dashboard", "index.html")
    return FileResponse(dashboard_path)
```

---

## 6. Systemd Service Integration

### superguard-telegram.service
```ini
[Unit]
Description=SuperGuard Telegram Alarm Bot
After=network.target postgresql.service redis.service superguard.service
Requires=superguard.service

[Service]
Type=simple
User=thomas
WorkingDirectory=/home/thomas/SuperGuard/superguard-core
EnvironmentFile=/home/thomas/SuperGuard/sguard.env
Environment=PYTHONPATH=/home/thomas/SuperGuard/superguard-light2:/home/thomas/SuperGuard/superguard-core
ExecStart=/home/thomas/.venv/bin/python -m superguard_light2.telegram.telethon_bot
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### Key Points
- `Requires=superguard.service` - bot depends on core API
- `EnvironmentFile` - loads bot token, chat ID from sguard.env
- `PYTHONPATH` - includes both superguard-light2 and superguard-core
- `Restart=always` - auto-restart on failure

---

## 7. Service Initialization Order (Critical)

### Correct Order in main.py lifespan
```python
# 1. Database
await init_db(settings.database_url)

# 2. Event Bus (Redis)
event_bus = await EventBus.create(settings.redis_url)

# 3. Plugin Manager
plugin_manager = PluginManager()
await plugin_manager.discover_plugins()

# 4. Services (with dependencies)
camera_manager = CameraManager(plugin_manager, event_bus, site_id)
detection_engine = DetectionEngine(plugin_manager, event_bus, site_id)
actuator_engine = ActuatorEngine(plugin_manager, event_bus, site_id)
alarm_engine = AlarmEngine(event_bus, site_id, actuator_engine)  # Needs actuator_engine
recording_service = RecordingService(event_bus, settings.storage_path)

# 5. External clients
mediamtx_client = MediaMTXClient(settings.mediamtx_api_url)

# 6. Telegram bot (optional, depends on all above)
telegram_bot_service = TelegramBotService(...)
await telegram_bot_service.start()

# 7. Set session factories
alarm_engine.set_session_factory(get_session_factory())
alarm_engine.set_plugin_manager(plugin_manager)

# 8. Start services
await camera_manager.start()
await detection_engine.start()
await alarm_engine.start()
await actuator_engine.start()
await recording_service.start()

# 9. Shutdown in REVERSE order
await telegram_bot_service.stop()  # First
await recording_service.stop()
await mediamtx_client.close()
await actuator_engine.stop()
await alarm_engine.stop()
await detection_engine.stop()
await camera_manager.stop()
await plugin_manager.shutdown()
await event_bus.close()
await close_db()
```

---

## 8. Common Pitfalls Encountered

### Duplicate route parameter error
**Error**: `ValueError: Duplicated param name site_id at path /sites/{site_id}/dashboard/sites/{site_id}/dashboard`
**Cause**: Router has `prefix="/sites/{site_id}/dashboard"` AND main.py includes with same prefix
**Fix**: Router uses `APIRouter(tags=["Dashboard"])` (no prefix), main.py applies prefix

### Missing logger in lifespan
**Error**: `NameError: logger is not defined` in lifespan function
**Fix**: Add `logger = logging.getLogger(__name__)` at module level before lifespan

### WebSocket 403 on connect
**Cause**: Token validation not implemented on WS endpoint
**Fix**: Add `verify_token(token)` check in websocket handler before `manager.connect()`

### superguard_light2 import errors
**Cause**: Package not in sys.path
**Fix**: Add path at module level in service file (see section 3)

### Detection model attribute errors
**Cause**: Using `Detection` model without importing from correct module
**Fix**: `from superguard_core.core.database import Detection` (not from models)

---

## 9. Test Commands for Validation

```bash
# Syntax check all new files
cd /home/thomas/SuperGuard/superguard-core
python3 -m py_compile superguard_core/main.py \
  superguard_core/services/mediamtx_client.py \
  superguard_core/services/telegram_bot_service.py \
  superguard_core/api/routes/mediamtx.py \
  superguard_core/api/routes/notification_rules.py \
  superguard_core/api/routes/dashboard.py

# Verify app creation and routes
python3 -c "
from superguard_core.main import create_app
app = create_app()
import json
spec = app.openapi()
paths = list(spec['paths'].keys())
for p in sorted(paths):
    print(p)
"
```

---

## 10. File Inventory

### Created Files
```
superguard_core/services/mediamtx_client.py
superguard_core/services/telegram_bot_service.py
superguard_core/api/routes/mediamtx.py
superguard_core/api/routes/notification_rules.py
superguard_core/api/routes/dashboard.py
superguard_core/dashboard/index.html
superguard-telegram.service
```

### Modified Files
```
superguard_core/main.py                          # Service integration
superguard_core/api/routes/__init__.py           # Route registry
superguard_core/services/__init__.py             # Service exports
superguard_core/plugins/cameras/rtsp.py          # SSL fix
superguard_core/plugins/cameras/hls.py           # SSL fix
```

---

## Next Steps for Phase 2
- Load testing with 8 cameras (configure in sguard.env)
- Flutter integration: connect dashboard WebSocket to Flutter app
- FCM/APNs push notifications
- Zone drawing + PTZ control UI
- Multi-site + ONVIF discovery