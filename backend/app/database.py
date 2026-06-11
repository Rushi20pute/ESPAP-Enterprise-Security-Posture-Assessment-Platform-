import logging
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

logger = logging.getLogger(__name__)

_is_sqlite = "sqlite" in settings.DATABASE_URL

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=20 if not _is_sqlite else 5,
    max_overflow=10 if not _is_sqlite else 5,
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)


if _is_sqlite:
    from sqlalchemy.dialects.sqlite import JSON
    from sqlalchemy.types import TypeDecorator

    class JSONBSqlite(TypeDecorator):
        impl = JSON
        cache_ok = True

        def load_dialect_impl(self, dialect):
            return dialect.type_descriptor(JSON())

    # Monkey-patch JSONB for SQLite
    import sqlalchemy.dialects.postgresql as pg
    pg.JSONB = JSONBSqlite

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    logger.info("Base tables synced (new tables only; schema migrations handled by Alembic)")
