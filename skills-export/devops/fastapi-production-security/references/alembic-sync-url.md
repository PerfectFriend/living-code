# Alembic Sync URL Workaround for AsyncPG

## Problem
Alembic migrations with `postgresql+asyncpg://` URL fail with:
```
MissingGreenlet: greenlet_spawn has not been called; can't call await_only() here
```

## Root Cause
Alembic's `run_migrations_online()` uses synchronous `engine_from_config()` which doesn't support async drivers like asyncpg.

## Solution: Use Sync URL for Migrations

### alembic/env.py - run_migrations_online()
```python
def run_migrations_online() -> None:
    from sqlalchemy import create_engine
    from sqlalchemy import pool
    
    # Use sync URL for alembic
    url = config.get_main_option("sqlalchemy.url")
    sync_url = url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    
    connectable = create_engine(sync_url, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )
        with context.begin_transaction():
            context.run_migrations()
```

### alembic.ini
```ini
sqlalchemy.url = postgresql+asyncpg://superguard:superguard@localhost:5432/superguard
```

### Required Packages
```bash
sudo apt-get install python3-asyncpg python3-psycopg2
```

## PostgreSQL Permissions
```sql
CREATE DATABASE superguard;
CREATE USER superguard WITH ENCRYPTED PASSWORD 'superguard';
GRANT ALL PRIVILEGES ON DATABASE superguard TO superguard;
GRANT CREATE ON SCHEMA public TO superguard;
ALTER SCHEMA public OWNER TO superguard;
-- For existing tables after initial migration:
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO superguard;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO superguard;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO superguard;
```

## Drop Schema Cleanup (if needed)
```sql
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
GRANT ALL ON SCHEMA public TO superguard;
ALTER SCHEMA public OWNER TO superguard;
```