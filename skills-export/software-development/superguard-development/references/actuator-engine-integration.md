# Actuator Engine Integration Pattern

## Problem
DetectionEngine triggers alarms but ActuatorEngine doesn't receive commands because it's not initialized in app.state when DetectionEngine initializes.

## Solution
Initialize ActuatorEngine BEFORE DetectionEngine in lifespan, store in app.state, then DetectionEngine._control_actuators can access it via `app.state.actuator_engine`.

## Correct Initialization Order in lifespan

```python
# In lifespan - CORRECT ORDER:
# 1. Start Redis manager
redis_manager = await get_redis_manager()

# 2. Start ActuatorEngine FIRST (needed by DetectionEngine)
from app.services.actuator_engine import get_actuator_engine
actuator_engine = await get_actuator_engine(redis_manager)
app.state.actuator_engine = actuator_engine

# 3. Start DetectionEngine with Redis WS manager
detection_engine = DetectionEngine(ws_manager=redis_manager)
await detection_engine.initialize()
detection_engine.start()
```

## DetectionEngine._control_actuators Access Pattern

```python
from app.main import app
actuator_engine = getattr(app.state, 'actuator_engine', None)
if actuator_engine:
    await actuator_engine.queue_command(actuator.id, "on" if on else "off")
```

## ActuatorEngine Flow
queue_command → _command_worker → _process_command → instance.actuator.set_state() → _update_db_state → WS broadcast actuator.status