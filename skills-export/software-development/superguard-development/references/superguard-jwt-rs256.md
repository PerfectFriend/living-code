# SuperGuard JWT RS256 Authentication

## Overview
JWT tokens use RSA-256 asymmetric signing (RS256 algorithm). No HS256 fallback - keys must be generated on first run.

## Key Generation
```bash
mkdir -p /home/thomas/SuperGuard/superguard-api/keys
cd /home/thomas/SuperGuard/superguard-api/keys
openssl genrsa -out private.pem 2048
openssl rsa -in private.pem -pubout -out public.pem
```

## Configuration (settings.py)
```python
jwt_algorithm: str = "RS256"
jwt_private_key_path: str = "./keys/private.pem"
jwt_public_key_path: str = "./keys/public.pem"
# jwt_secret_key: REMOVED - no HS256 fallback
```

## Token Creation (security.py)
```python
def create_access_token(subject: str, user_id: str, roles: List[str], expires_delta: Optional[timedelta] = None) -> str:
    private_key = _load_key(settings.jwt_private_key_path)
    if not private_key:
        raise RuntimeError("RSA private key not found at JWT_PRIVATE_KEY_PATH. Generate keys first.")
    return jwt.encode(payload, private_key, algorithm=settings.jwt_algorithm)

def decode_token(token: str) -> Optional[dict]:
    public_key = _load_key(settings.jwt_public_key_path)
    if not public_key:
        raise RuntimeError("RSA public key not found at JWT_PUBLIC_KEY_PATH. Generate keys first.")
    return jwt.decode(token, public_key, algorithms=[settings.jwt_algorithm])
```

## Token Payload
```json
{
  "sub": "username",
  "uid": "user-uuid",
  "roles": ["admin", "operator"],
  "exp": 1724544000,
  "iat": 1724543100,
  "type": "access"
}
```

## Refresh Tokens
Also signed with RS256, stored as SHA256 hash in `refresh_tokens` table.

## Migration from HS256
1. Generate RSA keys
2. Remove `jwt_secret_key` from config
3. Update `security.py` to raise on missing keys (no fallback)
4. All existing tokens become invalid (expected - users re-login)

## Testing
```bash
# Login to get token
TOKEN=$(curl -s -X POST http://localhost:3001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)

# Decode with public key (verify)
python3 -c "
import jwt
with open('keys/public.pem') as f:
    pub = f.read()
import requests
token = '$TOKEN'
print(jwt.decode(token, pub, algorithms=['RS256']))
"
```

## WebSocket Token Validation
Token passed as query param: `ws://host:3001/ws/site_id?token=ACCESS_TOKEN`

Validated in `websocket.py` before `manager.connect()`:
```python
token = websocket.query_params.get("token")
payload = decode_token(token)
if not payload:
    await websocket.close(code=4401, reason="Invalid token")
    return
```