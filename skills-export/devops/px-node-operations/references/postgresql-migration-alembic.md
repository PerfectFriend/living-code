# PostgreSQL Migration with Alembic - SuperGuard

## Overview
Complete migration from SQLite to PostgreSQL with Alembic for the SuperGuard API.

## Prerequisites
```bash
sudo apt-get install -y postgresql postgresql-contrib redis-server
sudo apt-get install -y python3-asyncpg python3-psycopg2
```

## Database Setup
```bash
sudo -u postgres psql -c "CREATE DATABASE superguard;"
sudo -u postgres psql -c "CREATE USER superguard WITH ENCRYPTED PASSWORD 'superguard';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE superguard TO superguard;"
sudo -u postgres psql -d superguard -c "GRANT ALL ON SCHEMA public TO superguard; ALTER SCHEMA public OWNER TO superguard;"
```

## Alembic Configuration

### alembic.ini
```ini
sqlalchemy.url = postgresql+asyncpg://superguard:superguard@localhost:5432/superguard
```

### alembic/env.py (key changes)
```python
# Use sync URL for alembic operations
sync_url = url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
connectable = create_engine(sync_url, poolclass=pool.NullPool)

# Import models for autogenerate
from app.models.models import Base
target_metadata = Base.metadata
```

## Migration Commands
```bash
cd superguard-api

# Generate initial migration
python3 -m alembic revision --autogenerate -m "Initial migration"

# Apply migrations
python3 -m alembic upgrade head

# Check current revision
python3 -m alembic current

# Create new migration after model changes
python3 -m alembic revision --autogenerate -m "Description of changes"
```

## Environment Configuration (.env)
```env
DATABASE_URL=postgresql+asyncpg://superguard:superguard@localhost:5432/superguard
REDIS_URL=redis://localhost:6379/0
```

## Database Pool Configuration (Critical Fix)
```python
# app/core/database.py
engine = create_async_engine(
    settings.database_url_async,
    echo=settings.debug,
    pool_pre_ping=False,  # Disable to avoid asyncpg event loop conflicts
    pool_size=5,
    max_overflow=10,
    poolclass=None,  # Use default async pool
)
```

## Key Fixes Applied

### 1. AsyncPG Event Loop Conflict
**Problem**: `RuntimeError: Task got Future attached to a different loop`
**Cause**: `pool_pre_ping=True` causes asyncpg to ping connections in wrong event loop
**Fix**: Set `pool_pre_ping=False` in engine configuration

### 2. PostgreSQL Permissions
**Problem**: `permission denied for schema public` / `DuplicateTableError`
**Fix**: 
```sql
GRANT ALL ON SCHEMA public TO superguard;
ALTER SCHEMA public OWNER TO superguard;
```

### 3. Missing Dependencies
```bash
sudo apt-get install -y python3-asyncpg python3-psycopg2
```

## Verification
```bash
# Check migration status
python3 -m alembic current

# Test API health
curl http://localhost:3001/health

# Test login
curl -X POST http://localhost:3001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}'
```

## Common Issues

### Duplicate Index Error
If migration fails with `relation "ix_audit_logs_created_at" already exists`:
```bash
sudo -u postgres psql -d superguard -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT ALL ON SCHEMA public TO superguard; ALTER SCHEMA public OWNER TO superguard;"
python3 -m alembic upgrade head
```

### Missing psycopg2 for Alembic
```bash
sudo apt-get install -y python3-psycopg2
```

## Files Modified
- `superguard-api/alembic.ini` - PostgreSQL connection URL
- `superguard-api/alembic/env.py` - Model imports, sync URL for migrations
- `superguard-api/app/core/config.py` - `database_url_async` property, PostgreSQL settings
- `superguard-api/app/core/database.py` - Pool configuration fixes
- `superguard-api/.env` - PostgreSQL connection string