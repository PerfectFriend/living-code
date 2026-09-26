# SuperGuard Fernet Encryption Utility

## Overview
`app/core/encryption.py` provides `ActuatorEncryption` class for encrypting/decrypting sensitive actuator configuration fields using Fernet (AES-128-CBC + HMAC).

## Files
- `app/core/encryption.py` - Main implementation
- `app/core/config.py` - `encryption_key` setting

## Key Management
- Key from `settings.encryption_key` (env var `SG_ENC_KEY`)
- Auto-generates on first run if not set
- Must persist in `.env` for production

## API
```python
from app.core.encryption import get_encryption

encryption = get_encryption()

# Encrypt single value
encrypted = encryption.encrypt("plain_value")

# Decrypt single value
plain = encryption.decrypt(encrypted)

# Encrypt specific fields in config dict
encrypted_config = encryption.encrypt_dict(config, fields=['local_key', 'device_id', 'ip', 'password'])

# Decrypt specific fields in config dict
decrypted_config = encryption.decrypt_dict(config, fields=['local_key', 'device_id', 'ip', 'password'])
```

## Integration Points
1. **Actuator CRUD endpoints** (`app/api/v1/endpoints/actuators.py`):
   - Create: encrypt before save
   - Update: encrypt config if provided
   - Read: decrypt before response

2. **Actuator Health Monitor** (`app/services/actuator_health.py`):
   - Decrypt config for health checks
   - Encrypt IP changes before saving

3. **Command Execution**:
   - Decrypt config to build `ActuatorConfig` for Tuya commands

## Migration Script
```python
from cryptography.fernet import Fernet
import sqlite3, json

key = "YOUR_SG_ENC_KEY"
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

## Security Notes
- Fernet provides authenticated encryption (confidentiality + integrity)
- Key rotation: generate new key, re-encrypt all data, update env var
- Legacy unencrypted values handled gracefully (returned as-is on decrypt failure)
- Key should be 32-byte base64-encoded string