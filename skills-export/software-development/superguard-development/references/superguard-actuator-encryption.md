# SuperGuard Actuator Config Encryption (Fernet)

## Overview
Sensitive actuator configuration fields are encrypted at rest using Fernet (AES-128-CBC + HMAC).

## Encrypted Fields
- `local_key` - Tuya local key
- `device_id` - Tuya device ID  
- `ip` - Actuator IP address
- `password` - Any password fields

## Key Management
- Key stored in `SG_ENC_KEY` environment variable
- Generated on first run: `Fernet.generate_key().decode()`
- Must be set in `.env` for persistence across restarts

## Usage in API Endpoints

### Create Actuator (encrypt on write)
```python
from app.core.encryption import get_encryption

@router.post("/sites/{site_id}/actuators")
async def create_actuator(req: ActuatorCreate, ...):
    encryption = get_encryption()
    req.config = encryption.encrypt_dict(req.config or {})
    act = Actuator(site_id=site_id, **req.model_dump())
    ...
```

### Read Actuator (decrypt on read)
```python
@router.get("/sites/{site_id}/actuators")
async def list_actuators(...):
    actuators = result.scalars().all()
    encryption = get_encryption()
    for act in actuators:
        if act.config:
            act.config = encryption.decrypt_dict(act.config)
    return actuators
```

### Command Actuator (decrypt for use)
```python
@router.post("/sites/{site_id}/actuators/{actuator_id}/command")
async def command_actuator(...):
    encryption = get_encryption()
    cfg = encryption.decrypt_dict(actuator.config or {})
    config = ActuatorConfig(
        ip=cfg.get('ip', ''),
        device_id=cfg.get('device_id', ''),
        local_key=cfg.get('local_key', ''),
        ...
    )
```

## Health Monitor Integration
```python
async def _check_single_actuator(self, db, actuator):
    encryption = get_encryption()
    cfg = encryption.decrypt_dict(actuator.config or {})
    
    config = ActuatorConfig(
        ip=cfg.get('ip', ''),
        device_id=cfg.get('device_id', ''),
        local_key=cfg.get('local_key', ''),
        ...
    )
    
    # If IP changed, encrypt before saving
    if result.get('ip_changed'):
        new_config = dict(cfg)
        new_config['ip'] = result['new_ip']
        new_config = encryption.encrypt_dict(new_config)
        actuator.config = new_config
```

## Migration: Encrypt Existing Data
```python
from cryptography.fernet import Fernet
import sqlite3, json

key = "SG_ENC_KEY_FROM_ENV"  # or generate new
fernet = Fernet(key.encode())

conn = sqlite3.connect('superguard.db')
cursor = conn.cursor()
cursor.execute('SELECT id, config FROM actuators')

for actuator_id, config_json in cursor.fetchall():
    config = json.loads(config_json)
    for field in ['local_key', 'device_id', 'ip', 'password']:
        if field in config and config[field]:
            config[field] = fernet.encrypt(str(config[field]).encode()).decode()
    
    cursor.execute('UPDATE actuators SET config = ? WHERE id = ?', 
                   (json.dumps(config), actuator_id))

conn.commit()
```

## Database Storage
- Stored as JSON with base64-encoded Fernet tokens
- Example: `{"local_key": "gAAAAABlX...", "device_id": "gAAAAABlY..."}`
- Decryption failures return original value (legacy support)