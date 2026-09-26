# SuperGuard Development - Error Transcripts and Solutions

This document contains detailed error transcripts encountered during SuperGuard development and their solutions.

## Error 1: SQLAlchemy Table Import Error
**Error:** `NameError: name 'Table' is not defined`
**Context:** Occurred when importing models in `superguard_core/core/database.py`
**Solution:** Added missing imports:
```python
from sqlalchemy import (
    String, Text, Integer, Float, Boolean, DateTime, ForeignKey,
    Enum as SQLEnum, JSON, Index, UniqueConstraint, func, Table, Column
)
```

## Error 2: Reserved Attribute Name in SQLAlchemy Model
**Error:** `sqlalchemy.exc.InvalidRequestError: Attribute name 'metadata' is reserved when using the Declarative API.`
**Context:** In `AlarmMedia` model where `metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)`
**Solution:** Renamed the field to avoid reserved word:
```python
media_metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
```

## Error 3: Missing Optional Import
**Error:** `NameError: name 'Optional' is not defined`
**Context:** In API route files like `alarms.py` and `media.py` where `Optional` was used in type hints
**Solution:** Added import at top of file:
```python
from typing import Optional, List, Dict, Any
```

## Error 4: TOML Syntax Error in pyproject.toml
**Error:** `tomllib.TOMLDecodeError: Invalid initial character for a key part (at line 87, column 21)`
**Context:** Incorrect syntax in `per-file-ignores` section
**Solution:** Changed from multi-line dictionary to single line:
```toml
# Before (invalid)
per-file-ignores = {
    "tests/*": ["S101", "S106", "B011"],
    "scripts/*": ["S101", "S106"],
}

# After (valid)
per-file-ignores = { "tests/*" = ["S101", "S106", "B011"], "scripts/*" = ["S101", "S106"] }
```

## Error 5: Setuptools Package Discovery Error
**Error:** `Multiple top-level packages discovered in a flat-layout: ['api', 'core', 'plugins', 'alembic', 'services', 'superguard_core'].`
**Context:** During `pip install -e .` when setuptools couldn't determine package structure
**Solution:** Added explicit package discovery configuration:
```toml
[tool.setuptools.packages.find]
where = ["."]
include = ["superguard_core*"]
exclude = ["tests*", "scripts*", "alembic*", "api*", "core*", "plugins*", "services*"]
```

## Error 6: Missing opentelemetry-exporter-prometheus Version
**Error:** `ERROR: No matching distribution found for opentelemetry-exporter-prometheus>=1.24.0`
**Context:** During dependency installation when requesting version not available in repository
**Solution:** Downgraded to available version:
```toml
"opentelemetry-exporter-prometheus>=0.65b0",
```

## Error 7: bcrypt/__about__ Attribute Error
**Error:** `AttributeError: module 'bcrypt' has no attribute '__about__'`
**Context:** When trying to hash passwords during database initialization
**Solution:** Downgraded bcrypt to compatible version:
```bash
pip install bcrypt==4.0.1
```

## Error 8: Missing email-validator for Pydantic
**Error:** `ImportError: email-validator is not installed, run 'pip install 'pydantic[email]'`
**Context:** When using EmailStr in Pydantic models for user registration
**Solution:** Installed required package:
```bash
pip install email-validator
```

## Error 9: Redis Connection Error
**Error:** `redis.exceptions.ConnectionError: Error 111 connecting to localhost:6379. Connection refused.`
**Context:** When EventBus tried to connect to Redis during application startup
**Solution:** Installed and started Redis server:
```bash
sudo apt-get install -y redis-server
sudo systemctl start redis-server
```

## Error 10: Missing Site ID for Service Initialization
**Error:** `TypeError: CameraManager.__init__() missing 1 required positional argument: 'site_id'`
**Context:** When initializing CameraManager in FastAPI lifespan manager without required site_id parameter
**Solution:** Obtained site_id from database before service initialization:
```python
# Get site ID for services that require it
from superguard_core.core.database import get_session_factory, Site
from sqlalchemy import select
site_id = 1  # default fallback
factory = get_session_factory()
async with factory() as session:
    result = await session.execute(select(Site).where(Site.is_active == True).limit(1))
    site = result.scalar_one_or_none()
    if site:
        site_id = site.id
```

## Error 11: Missing Site ID for DetectionEngine
**Error:** `TypeError: DetectionEngine.__init__() missing 1 required positional argument: 'site_id'`
**Context:** Similar to CameraManager, DetectionEngine also required site_id
**Solution:** Passed the obtained site_id to DetectionEngine constructor:
```python
detection_engine = DetectionEngine(plugin_manager, event_bus, site_id)
```

## Error 12: Address Already in Use
**Error:** `[Errno 98] Address already in use`
**Context:** When trying to start uvicorn on port 8000 but it was already occupied
**Solution:** Killed existing processes on the port:
```bash
fuser -k 8000/tcp  # or
pkill -f uvicorn
```

## Error 13: Plugin Status Attribute Missing
**Error:** `Cannot access attribute "PluginStatus" for class "[PluginName]Plugin"`
**Context:** When trying to set plugin status in actuator and notifier plugins
**Solution:** This indicates the base Plugin class needs to define PluginStatus enum or the import path is incorrect. In this case, the attribute was accessed via `self.PluginStatus` but should be accessed through the base class or imported properly.

## Error 14: NoneType Attribute Access
**Error:** `'post' is not a known attribute of 'None'` or `'get' is not a known attribute of 'None'`
**Context:** When HTTP session was not properly initialized before making requests
**Solution:** Ensure HTTP session is initialized in `initialize()` method before use:
```python
async def initialize(self, actuator: Actuator) -> None:
    self._actuator = actuator
    # ... other init ...
    self._http_session = aiohttp.ClientSession()
    await self._set_status(self.PluginStatus.LOADED)
    self._initialized = True
```

## Error 15: datetime vs float Type Mismatch
**Error:** `Argument of type "float" cannot be assigned to parameter "last_changed" of type "datetime"`
**Context:** When passing timestamp (float) to ActuatorState constructor expecting datetime
**Solution:** Convert float timestamp to datetime:
```python
# Instead of:
last_changed=time.time()
# Use:
last_changed=datetime.fromtimestamp(time.time())
# Or better:
last_changed=datetime.now()
```

## Error 16: ImportError for publish_auth_event
**Error:** `ImportError: cannot import name 'publish_auth_event' from 'superguard_core.core.events'`
**Context:** When auth routes tried to import publish_auth_event that didn't exist
**Solution:** Added the missing function to events.py:
```python
async def publish_auth_event(bus: "EventBus", event_type: str, data: Dict[str, Any]):
    """Publish auth-related system event."""
    await bus.publish(Streams.SYSTEM_EVENTS, data, event_type=event_type, source="auth")
```

## Error 17: Missing ActuatorState Import
**Error:** `cannot import name 'ActuatorState' from 'superguard_core.core.database'`
**Context:** When actuator_engine tried to import ActuatorState from database module
**Solution:** Corrected import to pull from plugins module where it's defined:
```python
# Changed from:
from superguard_core.core.database import Actuator, ActuatorState
# To:
from superguard_core.core.database import Actuator
from superguard_core.core.plugins import ActuatorState
```

## Error 18: Missing Import for PluginConfig in Notifiers
**Error:** Various "Cannot access attribute 'get' for class 'PluginConfig'" errors
**Context:** When notifier plugins tried to access configuration values
**Solution:** This was a static analysis issue - the PluginConfig class does have a get method, but the linter couldn't detect it. No code change needed, but ensured proper usage:
```python
self._smtp_host = self.config.get("smtp_host", "")
```

## Verification Steps
After applying fixes, verify functionality with:
1. `cd /home/thomas/SuperGuard/superguard-core && python -c "from superguard_core.main import app; print('App loaded successfully')"`
2. Start server: `uvicorn superguard_core.main:app --host 0.0.0.0 --port 8000 --reload`
3. Check health: `curl -s http://localhost:8000/api/health`
4. Test dashboard: Visit `http://localhost:8000/dashboard` in browser