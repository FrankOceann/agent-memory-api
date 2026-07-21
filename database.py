from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from models import Memory


DATABASE_URL = "sqlite:///memories.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


def create_db_and_tables(target_engine=None):
    if target_engine is None:
        target_engine = engine

    SQLModel.metadata.create_all(target_engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session