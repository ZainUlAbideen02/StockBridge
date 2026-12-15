from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.db.mongodb import MongoDatabaseManager
from app.schemas.health import HealthResponse


def create_app(
    settings: Settings | None = None,
    db_manager: MongoDatabaseManager | None = None,
) -> FastAPI:
    """Create and configure the StockBridge FastAPI application."""
    app_settings = settings or get_settings()
    database = db_manager or MongoDatabaseManager(
        uri=app_settings.mongodb_uri,
        db_name=app_settings.mongodb_db_name,
    )

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
        fastapi_app.state.settings = app_settings
        fastapi_app.state.db_manager = database
        await database.connect()
        try:
            yield
        finally:
            await database.close()

    fastapi_app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        lifespan=lifespan,
    )

    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @fastapi_app.get("/health", response_model=HealthResponse, tags=["system"])
    async def health_check(request: Request) -> HealthResponse:
        """Report service health and MongoDB dependency status."""
        current_settings: Settings = request.app.state.settings
        current_db: MongoDatabaseManager = request.app.state.db_manager
        db_status = await current_db.ping()
        overall_status = "ok" if db_status.status == "connected" else "degraded"
        return HealthResponse(
            status=overall_status,
            service=current_settings.app_name,
            version=current_settings.app_version,
            environment=current_settings.app_env,
            database=db_status,
        )

    return fastapi_app


app = create_app()
