from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.admin_console import setup_sqladmin
from app.api.v1.magic_confirm_routes import router as magic_router
from app.api.v1.merchant_routes import router as merchant_router
from app.api.v1.public_routes import router as public_router
from app.core.config import GENERATED_CDN_DIR, UPLOAD_DIR, settings
from app.core.database import AsyncSessionLocal, init_db_tables
from app.data.generate_demo_assets import ensure_demo_assets
from app.data.seed import seed_initial_tenants_and_guides
from app.services.maintenance_svc import purge_expired_inspect_images


class StaticCorsHeaderMiddleware(BaseHTTPMiddleware):
    """Ensure CDN/upload images allow Canvas crossOrigin='anonymous' without TaintedCanvas errors."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/cdn/") or request.url.path.startswith("/uploads/"):
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Vary"] = "Origin"
        return response


async def _hourly_privacy_purge_loop() -> None:
    while True:
        try:
            async with AsyncSessionLocal() as db:
                await purge_expired_inspect_images(db)
        except Exception:
            pass
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_demo_assets()
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await seed_initial_tenants_and_guides(db)
    purge_task = asyncio.create_task(_hourly_privacy_purge_loop())
    try:
        yield
    finally:
        purge_task.cancel()
        with suppress(asyncio.CancelledError):
            await purge_task


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    # Mount open-source SQLAdmin enterprise console at /sys-admin
    setup_sqladmin(app)

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-AK-DID", "Content-Disposition"],
    )
    app.add_middleware(StaticCorsHeaderMiddleware)

    app.include_router(public_router)
    app.include_router(magic_router)
    app.include_router(merchant_router)

    app.mount("/cdn", StaticFiles(directory=str(GENERATED_CDN_DIR)), name="cdn")
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
    return app


app = create_app()
