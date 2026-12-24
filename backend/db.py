import os
from contextlib import contextmanager
from urllib.parse import parse_qs, urlparse

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from models import Base

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None
_cached_dsn: str | None = None


def get_database_url() -> str:
    """Return normalized SQLAlchemy PostgreSQL connection URI from DATABASE_URL."""
    raw_url = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/enterprise_ops",
    ).strip()
    if raw_url.startswith("postgres://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgres://") :]
    elif raw_url.startswith("postgresql://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgresql://") :]
    return raw_url


def build_engine_config(database_url: str | None = None) -> tuple[str, dict]:
    """Build SQLAlchemy URL and connect_args with Supabase-compatible SSL defaults."""
    url = database_url or get_database_url()
    parsed = urlparse(url)
    query_params = parse_qs(parsed.query)

    connect_args: dict = {
        "connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
    }

    explicit_sslmode = os.getenv("DB_SSLMODE", "").strip()
    if explicit_sslmode:
        connect_args["sslmode"] = explicit_sslmode
    elif "sslmode" not in query_params:
        hostname = (parsed.hostname or "").lower()
        if hostname and hostname not in LOCAL_HOSTS:
            # Supabase / managed PostgreSQL instances require TLS connections.
            connect_args["sslmode"] = "require"

    return url, connect_args


def get_engine() -> Engine:
    """Return a lazily initialized SQLAlchemy Engine (recreated if DATABASE_URL changes)."""
    global _engine, _session_factory, _cached_dsn
    url, connect_args = build_engine_config()
    if _engine is None or _cached_dsn != url:
        if _engine is not None:
            _engine.dispose()
        _engine = create_engine(
            url,
            connect_args=connect_args,
            pool_pre_ping=True,
        )
        _session_factory = sessionmaker(
            bind=_engine,
            autoflush=False,
            expire_on_commit=False,
        )
        _cached_dsn = url
    return _engine


@contextmanager
def get_db_session(commit: bool = False):
    """Yield a SQLAlchemy Session with automatic commit/rollback for ACID guarantees."""
    get_engine()
    assert _session_factory is not None
    session = _session_factory()
    try:
        yield session
        if commit:
            session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """Create all tables and indexes defined in SQLAlchemy ORM metadata."""
    Base.metadata.create_all(bind=get_engine())
