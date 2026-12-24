import os

from sqlmodel import Session, SQLModel, create_engine

import src.models

# default matches the `db` service in compose.yaml, as seen from the host
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://support:support@localhost:5433/support"
)

engine = create_engine(DATABASE_URL)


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
    print(f"rebuilt {engine.url.render_as_string(hide_password=True)}")
