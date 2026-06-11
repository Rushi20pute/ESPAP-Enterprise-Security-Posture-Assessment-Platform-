import logging
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional

from app.config import settings


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        if settings.LOG_FILE:
            file_handler = RotatingFileHandler(
                settings.LOG_FILE,
                maxBytes=10 * 1024 * 1024,
                backupCount=5,
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger


class AuditLogger:
    def __init__(self):
        self.logger = get_logger("audit")

    def log(self, user_id: str, action: str, resource: str, details: dict):
        self.logger.info(
            "AUDIT",
            extra={
                "audit": {
                    "user_id": user_id,
                    "action": action,
                    "resource": resource,
                    "details": details,
                }
            },
        )


_audit_logger: Optional[AuditLogger] = None


def _get_audit_logger() -> AuditLogger:
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


def audit_log(user_id: str, action: str, resource: str, details: dict):
    _get_audit_logger().log(user_id, action, resource, details)
