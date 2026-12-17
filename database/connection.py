from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker
)

from config import (
    DATABASE_URL,
    DATABASE_ECHO,
    SQLITE_TIMEOUT_SECONDS
)


class Base(DeclarativeBase):
    pass


engine = create_engine(
    DATABASE_URL,
    echo=DATABASE_ECHO,
    connect_args={
        "check_same_thread": False,
        "timeout": SQLITE_TIMEOUT_SECONDS
    }
)


@event.listens_for(engine, "connect")
def configure_sqlite(
    dbapi_connection,
    connection_record
):

    cursor = dbapi_connection.cursor()

    cursor.execute("PRAGMA foreign_keys=ON")

    cursor.execute("PRAGMA journal_mode=WAL")

    cursor.close()


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


@contextmanager
def get_db():

    session = SessionLocal()

    try:

        yield session

        session.commit()

    except Exception:

        session.rollback()

        raise

    finally:

        session.close()


def initialize_database():

    # Import models before creating tables.

    from database import models

    Base.metadata.create_all(bind=engine)

    print("Application database initialized.")