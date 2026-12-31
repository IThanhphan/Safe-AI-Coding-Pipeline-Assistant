
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from database.models import Base


# Project root directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load environment variables.
load_dotenv(PROJECT_ROOT / ".env")

# Default database location.
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "database" / "pipeline.db"

DEFAULT_DATABASE_URL = (
    f"sqlite:///{DEFAULT_DATABASE_PATH.as_posix()}"
)

# Database configuration.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    DEFAULT_DATABASE_URL,
)


def _create_engine(database_url: str) -> Engine:
    """
    Create SQLAlchemy engine.

    SQLite requires check_same_thread=False for
    compatibility with multi-threaded application usage.
    """
    engine_options = {
        "pool_pre_ping": True,
    }

    if database_url.startswith("sqlite"):
        engine_options["connect_args"] = {
            "check_same_thread": False,
        }

    return create_engine(
        database_url,
        **engine_options,
    )


# Create database engine.
engine = _create_engine(DATABASE_URL)

# Create session factory.
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def init_db() -> None:
    """
    Initialize database tables.

    Creates tables that do not exist yet.
    Existing tables are not automatically modified.
    """
    if DATABASE_URL.startswith("sqlite"):
        DEFAULT_DATABASE_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    Base.metadata.create_all(bind=engine)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Provide a database session with transaction management.

    Commits when the operation succeeds.
    Rolls back when an exception occurs.
    Always closes the session.
    """
    session = SessionLocal()

    try:
        yield session
        session.commit()

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def close_db() -> None:
    """Dispose database connection pool."""
    engine.dispose()
