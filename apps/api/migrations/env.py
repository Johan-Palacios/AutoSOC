"""Structural migrations authenticate as migrator and create objects as NOLOGIN owner."""
from alembic import context
from sqlalchemy import create_engine, text, pool
from autosoc.database import load_url, verify_connection
from autosoc.database_policy import OWNER
from autosoc.persistence.models import Base

config = context.config
url = load_url("migrator")
target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as connection:
        verify_connection(connection.connection.driver_connection, "migrator")
        connection.rollback()
        with connection.begin():
            connection.execute(text("SET LOCAL ROLE " + OWNER))
            context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
            with context.begin_transaction():
                context.run_migrations()
