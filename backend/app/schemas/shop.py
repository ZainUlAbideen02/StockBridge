from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models import ShopStatus


class ShopCreate(BaseModel):
    shop_name: str = Field(min_length=2, max_length=120)
    owner_contact: str = Field(min_length=5, max_length=254)
    location: str = Field(min_length=2, max_length=200)
    business_category: str = Field(min_length=2, max_length=100)
    is_simulated: bool = True


class ShopUpdate(BaseModel):
    shop_name: str | None = Field(default=None, min_length=2, max_length=120)
    owner_contact: str | None = Field(default=None, min_length=5, max_length=254)
    location: str | None = Field(default=None, min_length=2, max_length=200)
    business_category: str | None = Field(default=None, min_length=2, max_length=100)

    @field_validator("shop_name", "owner_contact", "location", "business_category")
    @classmethod
    def reject_blank(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Field cannot be blank")
        return value


class ShopPublic(BaseModel):
    id: str
    owner_user_id: str
    shop_name: str
    owner_contact: str
    location: str
    business_category: str
    verification_status: ShopStatus
    is_simulated: bool
    created_at: datetime
    updated_at: datetime
