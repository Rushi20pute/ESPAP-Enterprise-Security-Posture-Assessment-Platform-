import logging
import os

from alembic.config import Config
from alembic import command
from alembic.script import ScriptDirectory
from alembic.runtime.environment import EnvironmentContext
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.config import settings

logger = logging.getLogger(__name__)

ALEMBIC_CFG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "alembic.ini")


def get_current_revision(engine: Engine) -> str | None:
    with engine.connect() as conn:
        context = MigrationContext.configure(conn)
        return context.get_current_revision()


def get_head_revision() -> str | None:
    cfg = Config(ALEMBIC_CFG_PATH)
    script = ScriptDirectory.from_config(cfg)
    return script.get_current_head()


def run_pending_migrations() -> bool:
    try:
        cfg = Config(ALEMBIC_CFG_PATH)
        cfg.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
        command.upgrade(cfg, "head")
        logger.info("Database migrations completed successfully")
        return True
    except Exception as e:
        logger.error(f"Database migration failed: {e}")
        return False


def check_schema_version() -> dict:
    try:
        engine = create_engine(
            settings.DATABASE_URL,
            connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
        )
        current = get_current_revision(engine)
        head = get_head_revision()
        engine.dispose()

        return {
            "ok": current == head,
            "current_revision": current,
            "head_revision": head,
            "pending": current != head,
        }
    except Exception as e:
        logger.warning(f"Schema version check failed: {e}")
        return {
            "ok": False,
            "current_revision": None,
            "head_revision": None,
            "pending": True,
            "error": str(e),
        }
