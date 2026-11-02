from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

import src.models

sqlite_file_name = "src/database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

engine = create_engine(sqlite_url)


@event.listens_for(Engine, "connect")
def _sqlite_foreign_keys_on(dbapi_connection, _):
    # SQLite ignores foreign keys unless enabled on every connection
    dbapi_connection.execute("PRAGMA foreign_keys=ON")


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def reset_db():
    """Drop and rebuild everything (no migrations, per project checklist)."""
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


if __name__ == "__main__":
    reset_db()
    print(f"rebuilt {sqlite_file_name}")
