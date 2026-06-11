import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool, create_engine

from alembic import context

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

from app.database import Base
from app.models import user, scan, report, organization, notification

target_metadata = Base.metadata

DB_URL = os.environ.get(
    "DATABASE_URL",
    "sqlite:///./sentinelx.db",
)

_is_sqlite = "sqlite" in DB_URL


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url") or DB_URL
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        DB_URL,
        connect_args={"check_same_thread": False} if _is_sqlite else {},
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=_is_sqlite,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
