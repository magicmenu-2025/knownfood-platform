from logging.config import fileConfig

import sqlalchemy as sa
from alembic import context
from alembic.runtime.environment import NameFilterParentNames, NameFilterType

from packages.core.db import database_url
from packages.core.models import Base

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def include_name(
    name: str | None, type_: NameFilterType, parent_names: NameFilterParentNames
) -> bool:
    return type_ != "schema" or name in {"canonical_core", "odbl_isolated"}


def run() -> None:
    if context.is_offline_mode():
        context.configure(url=database_url(), literal_binds=True, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    else:
        engine = sa.create_engine(database_url(), poolclass=sa.pool.NullPool)
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=Base.metadata,
                include_schemas=True,
                include_name=include_name,
            )
            with context.begin_transaction():
                context.run_migrations()
        engine.dispose()


run()
