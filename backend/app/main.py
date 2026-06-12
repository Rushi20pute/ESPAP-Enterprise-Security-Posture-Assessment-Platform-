import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.api.v1 import auth, scans, dashboard, reports, admin, assets, executive, findings
from app.middleware.security import SecurityHeadersMiddleware
from app.utils.migration import check_schema_version, run_pending_migrations

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

_schema_status = {"ok": True, "pending": False, "message": ""}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _schema_status
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    status = check_schema_version()
    _schema_status = status

    if status.get("pending"):
        logger.warning(
            f"Schema out of date: current={status.get('current_revision')} "
            f"head={status.get('head_revision')}. Running migrations..."
        )
        if run_pending_migrations():
            _schema_status = check_schema_version()
            logger.info("Schema is now up to date")
        else:
            logger.error("Failed to apply pending migrations")
            _schema_status["ok"] = False
            _schema_status["message"] = "Migration failed"

    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization skipped: {e}")
    yield
    logger.info(f"Shutting down {settings.APP_NAME}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"],
)

app.include_router(auth.router, prefix=f"{settings.API_PREFIX}/auth", tags=["Authentication"])
app.include_router(scans.router, prefix=f"{settings.API_PREFIX}/scans", tags=["Scans"])
app.include_router(dashboard.router, prefix=f"{settings.API_PREFIX}/dashboard", tags=["Dashboard"])
app.include_router(reports.router, prefix=f"{settings.API_PREFIX}/reports", tags=["Reports"])
app.include_router(admin.router, prefix=f"{settings.API_PREFIX}/admin", tags=["Administration"])
app.include_router(assets.router, prefix=f"{settings.API_PREFIX}", tags=["Assets"])
app.include_router(executive.router, prefix=f"{settings.API_PREFIX}", tags=["Executive"])
app.include_router(findings.router, prefix=f"{settings.API_PREFIX}", tags=["Findings"])


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.get("/health", tags=["Health"])
async def health_check():
    global _schema_status
    is_healthy = _schema_status.get("ok", True)
    return {
        "status": "healthy" if is_healthy else "degraded",
        "version": settings.APP_VERSION,
        "timestamp": time.time(),
        "database": {
            "schema_current": _schema_status.get("current_revision"),
            "schema_head": _schema_status.get("head_revision"),
            "migrations_pending": _schema_status.get("pending", False),
            "message": _schema_status.get("message", ""),
        },
    }


@app.get("/migrations/status", tags=["Migrations"])
async def migration_status():
    status = check_schema_version()
    return {
        "current_revision": status.get("current_revision"),
        "head_revision": status.get("head_revision"),
        "pending": status.get("pending", False),
        "ok": status.get("ok", False),
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
        "migrations": "/migrations/status",
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again later."},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
