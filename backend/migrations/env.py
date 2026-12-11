from alembic import context
from main import Base, engine
def run():
    with engine.connect() as connection:
        context.configure(connection=connection,target_metadata=Base.metadata,compare_type=True)
        with context.begin_transaction(): context.run_migrations()
if context.is_offline_mode():
    raise RuntimeError("Offline migrations not supported")
run()
