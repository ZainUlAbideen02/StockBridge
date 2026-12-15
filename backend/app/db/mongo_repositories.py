from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError

from app.db.mongodb import MongoDatabaseManager


class RepositoryDuplicateError(ValueError):
    def __init__(self, field: str) -> None:
        super().__init__(f"Duplicate {field}")
        self.field = field


class MongoBaseRepository:
    def __init__(self, collection: AsyncCollection[dict[str, Any]]) -> None:
        self.collection = collection

    @staticmethod
    def _document(document: dict[str, Any] | None) -> dict[str, Any] | None:
        if document is None:
            return None
        result = deepcopy(document)
        result.pop("_id", None)
        return result

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        item = deepcopy(data)
        item.setdefault("id", str(uuid4()))
        now = datetime.now(UTC)
        item.setdefault("created_at", now)
        item.setdefault("updated_at", now)
        try:
            await self.collection.insert_one(item)
        except DuplicateKeyError as exc:
            raise RepositoryDuplicateError(_duplicate_field(exc)) from None
        return deepcopy(item)

    async def get(self, item_id: str) -> dict[str, Any] | None:
        document = await self.collection.find_one({"id": item_id})
        return self._document(document)

    async def update(self, item_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
        changes = deepcopy(data)
        changes["updated_at"] = datetime.now(UTC)
        try:
            await self.collection.update_one(
                {"id": item_id},
                {"$set": changes},
            )
        except DuplicateKeyError as exc:
            raise RepositoryDuplicateError(_duplicate_field(exc)) from None
        return await self.get(item_id)

    async def delete(self, item_id: str) -> bool:
        result = await self.collection.delete_one({"id": item_id})
        return result.deleted_count > 0

    async def list(self, predicate: Any | None = None) -> list[dict[str, Any]]:
        documents = []
        async for document in self.collection.find({}):
            item = self._document(document)
            if item is not None and (predicate is None or predicate(item)):
                documents.append(item)
        return documents


def _duplicate_field(exc: DuplicateKeyError) -> str:
    key_value = getattr(exc, "details", {}).get("keyValue", {})
    if "email" in key_value:
        return "email"
    if "username" in key_value:
        return "username"
    if "owner_user_id" in key_value:
        return "shop owner"
    return "record"


class MongoUserRepository(MongoBaseRepository):
    async def find_by_email(self, email: str) -> dict[str, Any] | None:
        document = await self.collection.find_one({"email": email.lower()})
        return self._document(document)

    async def find_by_username(self, username: str) -> dict[str, Any] | None:
        document = await self.collection.find_one(
            {"username": {"$regex": f"^{username}$", "$options": "i"}}
        )
        return self._document(document)


class MongoShopRepository(MongoBaseRepository):
    async def find_by_owner(self, owner_user_id: str) -> dict[str, Any] | None:
        document = await self.collection.find_one({"owner_user_id": owner_user_id})
        return self._document(document)


class MongoInventoryRepository(MongoBaseRepository):
    pass


class MongoRepositories:
    def __init__(self, db_manager: MongoDatabaseManager) -> None:
        self.users = MongoUserRepository(db_manager.get_collection("users"))
        self.shops = MongoShopRepository(db_manager.get_collection("shops"))
        self.inventory = MongoInventoryRepository(db_manager.get_collection("inventory"))
        self.offers = MongoBaseRepository(db_manager.get_collection("offers"))
        self.payments = MongoBaseRepository(db_manager.get_collection("payments"))
        self.deliveries = MongoBaseRepository(db_manager.get_collection("deliveries"))
        self.predictions = MongoBaseRepository(db_manager.get_collection("predictions"))
        self.matches = MongoBaseRepository(db_manager.get_collection("matches"))
        self.audit_logs = MongoBaseRepository(db_manager.get_collection("audit_logs"))
