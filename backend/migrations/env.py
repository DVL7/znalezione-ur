from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url

import app.models  # noqa: F401
from app import db_roles
from app.config import get_settings
from app.db import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
migration_url = settings.migration_database_url or settings.database_url

# Adres bazy z .env, a nie z alembic.ini. % podwajamy, bo ConfigParser
# traktuje go jako początek interpolacji.
config.set_main_option("sqlalchemy.url", migration_url.replace("%", "%%"))

# Rola, którą łączy się aplikacja. None, gdy to ta sama rola co migracji:
# wtedy nie nadajemy uprawnień (app/db_roles.py).
app_role = make_url(settings.database_url).username
if app_role == make_url(migration_url).username:
    app_role = None
config.attributes.setdefault("app_role", app_role)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
            # destination_rev mają komendy zmieniające wersję (np. upgrade),
            # a check, current i revision tylko czytają bazę.
            role = config.attributes["app_role"]
            if role and "destination_rev" in context.get_context().opts:
                db_roles.sync_app_role(connection, role)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
