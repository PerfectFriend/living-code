# Alembic env.py with Sync URL Workaround

Complete `alembic/env.py` for use with asyncpg URL in alembic.ini but sync URL for migrations.

```python
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
from app.models.models import Base
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    from sqlalchemy import create_engine
    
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


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

## Key Points

1. **Sync URL conversion**: `url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")`
2. **Import models**: `from app.models.models import Base` after sys.path setup
3. **Sync engine**: Use `create_engine` with `pool.NullPool` instead of `engine_from_config`
4. **Requires psycopg2**: `sudo apt-get install python3-psycopg2`