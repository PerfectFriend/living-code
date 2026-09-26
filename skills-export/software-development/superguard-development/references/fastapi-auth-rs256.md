# FastAPI Auth Token Validation (RS256)

## Overview
SuperGuard uses RSA-256 (RS256) for JWT token signing/validation. This document covers key generation, configuration, and common issues.

## Key Generation
```bash
# Generate private key (2048-bit RSA)
openssl genrsa -out keys/private.pem 2048

# Extract public key
openssl rsa -in keys/private.pem -pubout -out keys/public.pem

# Secure private key
chmod 600 keys/private.pem
```

## Configuration (.env)
```ini
JWT_ALGORITHM=RS256
JWT_PRIVATE_KEY_PATH=./keys/private.pem
JWT_PUBLIC_KEY_PATH=./keys/public.pem
JWT_SECRET_KEY=fallback-secret-for-dev-only  # HS256 fallback when keys missing
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

## Security Module Implementation
```python
# app/core/security.py
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone

def _load_key(path: str) -> Optional[str]:
    p = Path(path)
    if p.exists():
        return p.read_text()
    return None

def create_access_token(subject: str, user_id: str, roles: List[str], expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {
        "sub": subject,
        "uid": user_id,
        "roles": roles,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }
    private_key = _load_key(settings.jwt_private_key_path)
    if private_key:
        return jwt.encode(payload, private_key, algorithm=settings.jwt_algorithm)  # RS256
    # Fallback for dev
    return jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")

def decode_token(token: str) -> Optional[dict]:
    try:
        public_key = _load_key(settings.jwt_public_key_path)
        if public_key:
            return jwt.decode(token, public_key, algorithms=[settings.jwt_algorithm])  # RS256
        return jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
    except JWTError:
        return None
```

## Common Issues
1. **Invalid token on /me** - Token signed with RS256 but validated with HS256 (or vice versa)
2. **Key not found** - `JWT_PRIVATE_KEY_PATH` / `JWT_PUBLIC_KEY_PATH` incorrect or files missing
3. **Algorithm mismatch** - `jwt_algorithm` in settings must match encode/decode calls (RS256)
4. **Permissions** - Private key must be readable by app user (chmod 600)

## Debugging
```bash
# Test key pair
python3 -c "
import jwt
from datetime import datetime, timedelta, timezone
with open('keys/private.pem') as f: pk = f.read()
with open('keys/public.pem') as f: pub = f.read()
token = jwt.encode({'sub': 'test', 'exp': datetime.now(timezone.utc) + timedelta(minutes=5)}, pk, algorithm='RS256')
print('Token:', token[:50])
print('Decoded:', jwt.decode(token, pub, algorithms=['RS256']))
"
```