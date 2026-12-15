from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.mongodb import MongoDatabaseManager
from app.main import create_app
from app.schemas.health import DependencyStatus


class ConnectedDatabaseStub(MongoDatabaseManager):
    """Stub database manager simulating a healthy MongoDB connection."""

    def __init__(self) -> None:
        super().__init__(uri="mongodb://stub:27017", db_name="stockbridge_test")

    async def connect(self) -> DependencyStatus:
        return DependencyStatus(status="connected")

    async def ping(self) -> DependencyStatus:
        return DependencyStatus(status="connected")

    async def close(self) -> None:
        return None

    def get_collection(self, name: str):
        return {}


def test_health_without_mongodb_uri() -> None:
    """Server starts cleanly and reports degraded/not_configured when MONGODB_URI is empty."""
    settings = Settings(mongodb_uri=None, app_env="test")
    app = create_app(settings=settings)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["service"] == "StockBridge API"
    assert payload["environment"] == "test"
    assert payload["database"]["status"] == "not_configured"
    assert payload["database"]["detail"]


def test_health_when_mongodb_is_unreachable() -> None:
    """Server starts cleanly and reports unavailable when MongoDB cannot be reached."""
    settings = Settings(mongodb_uri="mongodb://127.0.0.1:27999", app_env="test")
    db_manager = MongoDatabaseManager(
        uri=settings.mongodb_uri,
        db_name=settings.mongodb_db_name,
        timeout_ms=150,
    )
    app = create_app(settings=settings, db_manager=db_manager)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"]["status"] == "unavailable"
    assert payload["database"]["detail"]


def test_health_when_mongodb_is_connected() -> None:
    """Server reports ok when MongoDB dependency is connected."""
    settings = Settings(mongodb_uri="mongodb://stub:27017", app_env="test")
    app = create_app(settings=settings, db_manager=ConnectedDatabaseStub())

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"]["status"] == "connected"
    assert payload["database"]["detail"] is None
