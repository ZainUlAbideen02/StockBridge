from enum import StrEnum


class UserRole(StrEnum):
    user = "user"
    admin = "admin"


class ShopStatus(StrEnum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    suspended = "suspended"


class InventoryCondition(StrEnum):
    new = "new"
    like_new = "like_new"
    used = "used"
    refurbished = "refurbished"
    damaged = "damaged"


class InventoryStatus(StrEnum):
    draft = "draft"
    active = "active"
    sold = "sold"
    archived = "archived"
