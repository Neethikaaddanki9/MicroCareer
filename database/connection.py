"""Database connection and session management for MicroCareer."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "microcareer.db"


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all MicroCareer models."""


def _read_secret_database_url() -> Optional[str]:
    """Safely inspect Streamlit secrets for DATABASE_URL if running under Streamlit."""
    try:
        import streamlit as st

        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"]).strip()
    except Exception:
        return None
    return None


def get_database_url() -> str:
    """Resolve the active database URL from environment, Streamlit secrets, or local SQLite."""
    url = os.getenv("DATABASE_URL", "").strip() or _read_secret_database_url() or ""
    if not url:
        DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    if url.startswith("sqlite:///"):
        raw_path = url.replace("sqlite:///", "", 1)
        if raw_path and raw_path != ":memory:":
            db_file = Path(raw_path)
            if not db_file.is_absolute():
                db_file = BASE_DIR / db_file
            db_file.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{db_file.as_posix()}"

    return url


def is_sqlite_url(url: Optional[str] = None) -> bool:
    """Return True if the active database uses SQLite."""
    resolved = url or get_database_url()
    return resolved.startswith("sqlite")


_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker[Session]] = None


def _attach_sqlite_pragmas(engine: Engine) -> None:
    """Ensure SQLite enforces foreign key constraints on every connection."""

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def get_engine(force_url: Optional[str] = None) -> Engine:
    """Return the singleton SQLAlchemy engine, creating it if needed."""
    global _engine, _SessionLocal
    if _engine is None or force_url is not None:
        db_url = force_url or get_database_url()
        connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
        engine = create_engine(
            db_url,
            connect_args=connect_args,
            pool_pre_ping=True,
            future=True,
        )
        if db_url.startswith("sqlite"):
            _attach_sqlite_pragmas(engine)
        if force_url is not None:
            return engine
        _engine = engine
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return _engine


def reset_engine(new_url: Optional[str] = None) -> Engine:
    """Dispose the existing engine and reinitialize (primarily used in tests)."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None
    if new_url:
        os.environ["DATABASE_URL"] = new_url
    return get_engine()


def get_session_factory() -> sessionmaker[Session]:
    """Return the configured sessionmaker."""
    global _SessionLocal
    if _SessionLocal is None:
        get_engine()
    assert _SessionLocal is not None
    return _SessionLocal


@contextmanager
def db_session() -> Generator[Session, None, None]:
    """Provide a transactional database session context manager."""
    factory = get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
