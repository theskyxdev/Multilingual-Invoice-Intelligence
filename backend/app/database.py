"""
SQLAlchemy database engine and session setup.

All monetary values are stored as INTEGER paise (1 rupee = 100 paise) to avoid 
floating-point rounding errors.
"""
from pathlib import Path
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from .config import settings
from .models import Base

# Resolve DB path relative to this file (backend/app/database.py → backend/database/)
# This ensures the path is correct regardless of where uvicorn is launched from.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_DB_DIR = _BACKEND_DIR / "database"
_DB_DIR.mkdir(parents=True, exist_ok=True)
_DB_PATH = _DB_DIR / "invoice.db"
_DATABASE_URL = f"sqlite:///{_DB_PATH}"

# Create engine with SQLite
# check_same_thread=False is required for SQLite to work with FastAPI
engine = create_engine(
    _DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Database session dependency for FastAPI.
    Yields a session and ensures it's closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    """Create all database tables if they don't exist."""
    Base.metadata.create_all(bind=engine)