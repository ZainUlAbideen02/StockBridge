from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.admin.router import router as admin_router_alias
from app.auth.router import router as auth_router
from app.core.config import Settings, get_settings
from app.db.mongo_repositories import MongoRepositories
from app.db.mongodb import MongoDatabaseManager
from app.inventory.router import router as inventory_router
from app.repositories import InMemoryRepositories
from app.schemas.health import HealthResponse
from app.serving.router import matches_router, metrics_router, predictions_router
from app.shops.router import admin_router
from app.shops.router import router as shops_router
from app.workflows.router import deliveries_router, offers_router, payments_router


def create_app(
    settings: Settings | None = None,
    db_manager: MongoDatabaseManager | None = None,
    repositories: InMemoryRepositories | object | None = None,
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
        fastapi_app.state.model_artifact_dir = "artifacts/sell_through"
        fastapi_app.state.model_artifact = None
        model_path = fastapi_app.state.model_artifact_dir + "/sell_through_v1.joblib"
        if __import__("pathlib").Path(model_path).exists():
            import joblib

            fastapi_app.state.model_artifact = joblib.load(model_path)
        connection_status = await database.connect()
        if repositories is not None:
            fastapi_app.state.repositories = repositories
            fastapi_app.state.persistence_mode = "test_in_memory"
        elif app_settings.mongodb_uri and connection_status.status == "connected":
            fastapi_app.state.repositories = MongoRepositories(database)
            fastapi_app.state.persistence_mode = "mongodb"
            await database.ensure_indexes()
        elif app_settings.mongodb_uri:
            fastapi_app.state.repositories = InMemoryRepositories()
            fastapi_app.state.persistence_mode = "in_memory_mongodb_unavailable"
        else:
            fastapi_app.state.repositories = InMemoryRepositories()
            fastapi_app.state.persistence_mode = "in_memory"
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

    fastapi_app.include_router(auth_router)
    fastapi_app.include_router(shops_router)
    fastapi_app.include_router(admin_router)
    fastapi_app.include_router(inventory_router)
    fastapi_app.include_router(offers_router)
    fastapi_app.include_router(payments_router)
    fastapi_app.include_router(deliveries_router)
    fastapi_app.include_router(predictions_router)
    fastapi_app.include_router(matches_router)
    fastapi_app.include_router(metrics_router)
    fastapi_app.include_router(admin_router_alias)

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
            persistence_mode=request.app.state.persistence_mode,
        )

    return fastapi_app


app = create_app()
