from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import agent as agent_router
from app.api import auth as auth_router
from app.api import commerce as commerce_router
from app.api import eval as eval_router
from app.api import group_orders as group_orders_router
from app.api import orders as orders_router
from app.core.config import get_settings
from app.database.seed import ensure_db_initialized_and_seeded
from app.database.session import SessionLocal
from app.mcp.server import create_mcp_http_app, create_mcp_server
from app.models.models import Dish, Restaurant
from app.simulator.worker import order_simulator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    mcp_server = create_mcp_server()
    mcp_http_app = create_mcp_http_app(mcp_server)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        seed_stats = ensure_db_initialized_and_seeded()
        logger.info("Database ready: %s", seed_stats)
        order_simulator.start()
        try:
            async with mcp_server.session_manager.run():
                yield
        finally:
            await order_simulator.stop()

    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Twiggy Genie AI Food Ordering Platform & Authenticated MCP Server",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def safe_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred."},
        )

    prefix = settings.API_V1_PREFIX
    app.include_router(auth_router.router, prefix=prefix)
    app.include_router(eval_router.router, prefix=prefix)
    app.include_router(commerce_router.router, prefix=prefix)
    app.include_router(orders_router.router, prefix=prefix)
    app.include_router(group_orders_router.router, prefix=prefix)
    app.include_router(agent_router.router, prefix=prefix)

    @app.get("/health")
    def health():
        db = SessionLocal()
        try:
            restaurants = db.query(Restaurant).count()
            dishes = db.query(Dish).count()
        finally:
            db.close()
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "restaurants": restaurants,
            "dishes": dishes,
            "mcp_endpoint": "/mcp",
        }

    # Mount the authenticated MCP Streamable HTTP server (exposes /mcp)
    app.mount("/", mcp_http_app)
    return app


app = create_app()
