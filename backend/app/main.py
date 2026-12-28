from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.admin_console import setup_sqladmin
from app.api.h5_routes import router as h5_router
from app.api.lookup_routes import router as lookup_router
from app.api.guide_routes import router as guide_router
from app.api.ops_routes import router as ops_router
from app.api.support_routes import router as support_router
from app.api.merchant_routes import router as merchant_router
from app.api.v1.merchant_routes import router as v1_merchant_router
from app.core.config import GENERATED_CDN_DIR, UPLOAD_DIR, settings
from app.core.database import AsyncSessionLocal, init_db_tables
from app.data.generate_demo_assets import ensure_demo_assets
from app.services.maintenance_svc import purge_expired_unbound_uploads, run_scheduled_weekly_reports
from app.services.seed_svc import seed_default_merchants_if_empty
from app.services.source_inbox_svc import sync_all_legacy_product_entries


class StaticCorsHeaderMiddleware(BaseHTTPMiddleware):
    """Ensure CDN/upload images allow Canvas crossOrigin='anonymous' without TaintedCanvas errors."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/cdn/") or request.url.path.startswith("/uploads/"):
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Vary"] = "Origin"
        return response


async def _periodic_photo_cleanup_loop() -> None:
    while True:
        await asyncio.sleep(6 * 3600)
        with suppress(Exception):
            async with AsyncSessionLocal() as db:
                await purge_expired_unbound_uploads(db, retention_hours=72)


async def _weekly_report_scheduler_loop() -> None:
    while True:
        await asyncio.sleep(1800)
        with suppress(Exception):
            async with AsyncSessionLocal() as db:
                await run_scheduled_weekly_reports(db)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.load_demo_data and settings.ops_environment != "field":
        ensure_demo_assets()
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        if settings.load_demo_data and settings.ops_environment != "field":
            await seed_default_merchants_if_empty(db)
        with suppress(Exception):
            await sync_all_legacy_product_entries(db)
        with suppress(Exception):
            await purge_expired_unbound_uploads(db, retention_hours=72)
    cleanup_task = asyncio.create_task(_periodic_photo_cleanup_loop())
    weekly_task = asyncio.create_task(_weekly_report_scheduler_loop())
    try:
        yield
    finally:
        cleanup_task.cancel()
        weekly_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task
        with suppress(asyncio.CancelledError):
            await weekly_task


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    app.add_middleware(StaticCorsHeaderMiddleware)

    app.include_router(h5_router)
    app.include_router(merchant_router)
    app.include_router(v1_merchant_router)
    app.include_router(lookup_router)
    app.include_router(guide_router)
    app.include_router(support_router)
    app.include_router(ops_router)

    setup_sqladmin(app)

    app.mount("/cdn", StaticFiles(directory=str(GENERATED_CDN_DIR)), name="cdn")
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
    return app


app = create_app()
