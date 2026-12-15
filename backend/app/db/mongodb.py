import logging
from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import PyMongoError

from app.schemas.health import DependencyStatus

logger = logging.getLogger(__name__)

PLANNED_COLLECTIONS: tuple[str, ...] = (
    "users",
    "shops",
    "inventory",
    "predictions",
    "matches",
    "offers",
    "payments",
    "deliveries",
    "audit_logs",
)


class MongoDatabaseManager:
    """Manages an optional MongoDB connection without blocking server startup."""

    def __init__(
        self,
        uri: str | None,
        db_name: str,
        timeout_ms: int = 2000,
    ) -> None:
        self.uri = uri.strip() if uri and uri.strip() else None
        self.db_name = db_name
        self.timeout_ms = timeout_ms
        self._client: AsyncMongoClient[dict[str, Any]] | None = None

    async def connect(self) -> DependencyStatus:
        """Attempt to connect and ping MongoDB; never raise if MongoDB is unavailable."""
        if not self.uri:
            return DependencyStatus(
                status="not_configured",
                detail="MONGODB_URI is not set; running without database persistence.",
            )

        try:
            self._client = AsyncMongoClient(
                self.uri,
                serverSelectionTimeoutMS=self.timeout_ms,
                connectTimeoutMS=self.timeout_ms,
            )
            await self._client.admin.command("ping")
            return DependencyStatus(status="connected")
        except (PyMongoError, OSError, ValueError) as exc:
            logger.warning("MongoDB unavailable during startup: %s", exc)
            await self.close()
            return DependencyStatus(
                status="unavailable",
                detail=f"Unable to reach MongoDB: {type(exc).__name__}",
            )

    async def ping(self) -> DependencyStatus:
        """Check current MongoDB connectivity for health reporting."""
        if not self.uri:
            return DependencyStatus(
                status="not_configured",
                detail="MONGODB_URI is not set; running without database persistence.",
            )

        if self._client is None:
            return await self.connect()

        try:
            await self._client.admin.command("ping")
            return DependencyStatus(status="connected")
        except (PyMongoError, OSError) as exc:
            logger.warning("MongoDB health ping failed: %s", exc)
            return DependencyStatus(
                status="unavailable",
                detail=f"MongoDB ping failed: {type(exc).__name__}",
            )

    def get_collection(self, name: str) -> AsyncCollection[dict[str, Any]]:
        """Return a handle to a MongoDB collection for future feature modules."""
        if self._client is None:
            raise RuntimeError("MongoDB client is not connected.")
        return self._client[self.db_name][name]

    async def close(self) -> None:
        """Close the MongoDB client if initialized."""
        if self._client is not None:
            await self._client.close()
            self._client = None

    async def ensure_indexes(self) -> None:
        """Create useful indexes when MongoDB-backed repositories are enabled."""
        if self._client is None:
            return
        database = self._client[self.db_name]
        await database["users"].create_index("email", unique=True)
        await database["users"].create_index("username", unique=True)
        await database["shops"].create_index("owner_user_id", unique=True)
        await database["shops"].create_index("verification_status")
        await database["inventory"].create_index("shop_id")
        await database["inventory"].create_index(
            [("category", 1), ("location", 1), ("listing_status", 1)],
        )
        await database["inventory"].create_index("category")
        await database["inventory"].create_index("location")
        await database["inventory"].create_index("listing_status")
        await database["offers"].create_index("offerer_shop_id")
        await database["offers"].create_index("recipient_shop_id")
        await database["payments"].create_index("offer_id")
        await database["deliveries"].create_index("offer_id")
        await database["predictions"].create_index("user_id")
        await database["matches"].create_index("user_id")
        await database["audit_logs"].create_index("actor_user_id")
