"""Alembic environment. URL precedence: ``-x url=...`` > config attribute > LIP_DATABASE_URL."""

from alembic import context
from sqlalchemy import engine_from_config, pool

import lip.corpus.models  # noqa: F401  (registers tables on Base.metadata)
from lip.platform.db import Base
from lip.platform.settings import get_settings

config = context.config
url = (
    context.get_x_argument(as_dictionary=True).get("url")
    or config.attributes.get("url")
    or get_settings().database_url
)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        {"sqlalchemy.url": url}, prefix="sqlalchemy.", poolclass=pool.NullPool
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
