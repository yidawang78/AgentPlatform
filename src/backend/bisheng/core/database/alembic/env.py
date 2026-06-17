import os
from logging.config import fileConfig

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
if context.is_offline_mode():
    target_metadata = None
else:
    from bisheng.common.models.base import SQLModelSerializable

    target_metadata = SQLModelSerializable.metadata


# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def _get_offline_database_url() -> str:
    """Return a dialect URL for offline SQL generation.

    Offline mode does not connect to the database. The URL is used by Alembic to
    pick SQL dialect rules when generating SQL files for source acceptance.
    """

    return (
        config.get_main_option("sqlalchemy.url")
        or os.getenv("BISHENG_DATABASE_URL")
        or os.getenv("DATABASE_URL")
        or "mysql+pymysql://bisheng:bisheng@localhost:3306/bisheng"
    )


def run_migrations_offline() -> None:
    """Run migrations in offline mode and emit SQL to stdout."""

    context.configure(
        url=_get_offline_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """

    from bisheng.core.database.manager import sync_get_database_connection
    database_conn_manager = sync_get_database_connection()

    with database_conn_manager.engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
