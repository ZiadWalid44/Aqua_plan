"""Alembic migration environment."""

from logging.config import fileConfig
from alembic import context
from sqlalchemy import pool

from backend.app.core.config import get_settings
from backend.app.database.base import Base, create_sqlite_engine
from backend.app.database import models  # noqa: F401
from backend.app.database import stage2_models  # noqa: F401
from backend.app.database import stage3_models  # noqa: F401
from backend.app.database import stage7_models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    override = config.get_main_option("sqlalchemy.url")
    if override:
        return override
    settings = get_settings()
    settings.db_dir.mkdir(parents=True, exist_ok=True)
    return settings.database_url


def run_migrations_offline() -> None:
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_sqlite_engine(get_url())
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            poolclass=pool.NullPool,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
