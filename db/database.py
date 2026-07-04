# ============================================================
# db/database.py — SQLAlchemy Engine & Session Factory
# ============================================================
# Provides:
#   engine  — SQLAlchemy engine connected to Supabase PostgreSQL
#   Session — session factory (use as a context manager in routes)
#   get_db  — Flask dependency helper yielding a session
#   init_db — creates all tables if they don't exist
# ============================================================

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from config import DATABASE_URL


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


# ── Engine ────────────────────────────────────────────────────
# pool_pre_ping checks the connection is alive before using it,
# which handles Supabase's idle connection drops gracefully.
def _make_engine():
    if not DATABASE_URL or DATABASE_URL == "postgresql://postgres:YOUR_PASSWORD@db.YOUR_PROJECT.supabase.co:5432/postgres":
        return None
    return create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )

engine = _make_engine()

# ── Session factory ───────────────────────────────────────────
Session = sessionmaker(bind=engine, autocommit=False, autoflush=False) if engine else None


def get_db():
    """Yield a SQLAlchemy session and close it when done.
    Usage in a route:
        with get_db() as db:
            db.add(obj)
            db.commit()
    """
    if Session is None:
        raise RuntimeError("DATABASE_URL is not configured. Set it in your .env file.")
    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """Create all tables defined in models. Safe to call multiple times."""
    if engine is None:
        print("[db] DATABASE_URL not set — skipping table creation.")
        return
    # Import models so Base knows about them before create_all
    from db import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    print("[db] Tables created / verified.")
