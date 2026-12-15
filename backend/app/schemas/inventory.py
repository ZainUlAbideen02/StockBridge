from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models import InventoryCondition, InventoryStatus


class InventoryCreate(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    product_name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=2000)
    quantity: int = Field(gt=0, le=1000000)
    condition: InventoryCondition
    unit_cost: float = Field(gt=0)
    asking_price: float = Field(gt=0)
    location: str = Field(min_length=2, max_length=200)
    inventory_age_days: int = Field(ge=0, le=36500)
    target_sell_through_days: int = Field(gt=0, le=3650)
    listing_status: InventoryStatus = InventoryStatus.draft
    is_simulated: bool = True

    @field_validator("category", "product_name", "location")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Field cannot be blank")
        return value


class InventoryUpdate(BaseModel):
    category: str | None = Field(default=None, min_length=2, max_length=100)
    product_name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    quantity: int | None = Field(default=None, gt=0, le=1000000)
    condition: InventoryCondition | None = None
    unit_cost: float | None = Field(default=None, gt=0)
    asking_price: float | None = Field(default=None, gt=0)
    location: str | None = Field(default=None, min_length=2, max_length=200)
    inventory_age_days: int | None = Field(default=None, ge=0, le=36500)
    target_sell_through_days: int | None = Field(default=None, gt=0, le=3650)
    listing_status: InventoryStatus | None = None
    is_simulated: bool | None = None


class InventoryPublic(BaseModel):
    id: str
    shop_id: str
    category: str
    product_name: str
    description: str
    quantity: int
    condition: InventoryCondition
    unit_cost: float
    asking_price: float
    location: str
    inventory_age_days: int
    target_sell_through_days: int
    listing_status: InventoryStatus
    is_simulated: bool
    created_at: datetime
    updated_at: datetime
