from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from threading import RLock
from typing import Any
from uuid import uuid4


def utc_now() -> datetime:
    return datetime.now(UTC)


class InMemoryRepository:
    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}
        self._lock = RLock()

    def _next_id(self) -> str:
        return str(uuid4())

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        item = deepcopy(data)
        item_id = item.get("id") or self._next_id()
        now = utc_now()
        item["id"] = item_id
        item.setdefault("created_at", now)
        item.setdefault("updated_at", now)
        with self._lock:
            self._items[item_id] = item
            return deepcopy(item)

    async def get(self, item_id: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._items.get(item_id)
            return deepcopy(item) if item else None

    async def update(self, item_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            if item_id not in self._items:
                return None
            item = deepcopy(self._items[item_id])
            item.update(deepcopy(data))
            item["updated_at"] = utc_now()
            self._items[item_id] = item
            return deepcopy(item)

    async def delete(self, item_id: str) -> bool:
        with self._lock:
            return self._items.pop(item_id, None) is not None

    async def list(self, predicate: Any | None = None) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._items.values())
        if predicate is not None:
            items = [item for item in items if predicate(item)]
        return deepcopy(items)


class UserRepository(InMemoryRepository):
    async def find_by_email(self, email: str) -> dict[str, Any] | None:
        email = email.lower()
        items = await self.list()
        return next((item for item in items if item["email"].lower() == email), None)

    async def find_by_username(self, username: str) -> dict[str, Any] | None:
        username = username.lower()
        items = await self.list()
        return next((item for item in items if item["username"].lower() == username), None)


class ShopRepository(InMemoryRepository):
    async def find_by_owner(self, owner_user_id: str) -> dict[str, Any] | None:
        items = await self.list()
        return next(
            (item for item in items if item["owner_user_id"] == owner_user_id),
            None,
        )


class InventoryRepository(InMemoryRepository):
    pass


class InMemoryRepositories:
    """In-memory repository bundle used for local startup and isolated tests."""

    def __init__(self) -> None:
        self.users = UserRepository()
        self.shops = ShopRepository()
        self.inventory = InventoryRepository()
        self.offers = InMemoryRepository()
        self.payments = InMemoryRepository()
        self.deliveries = InMemoryRepository()
        self.predictions = InMemoryRepository()
        self.matches = InMemoryRepository()
        self.audit_logs = InMemoryRepository()
