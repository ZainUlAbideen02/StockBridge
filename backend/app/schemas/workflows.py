from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class OfferType(StrEnum):
    purchase = "purchase"
    swap = "swap"
    mixed = "mixed"


class OfferStatus(StrEnum):
    pending = "pending"
    counteroffer = "counteroffer"
    accepted = "accepted"
    rejected = "rejected"
    cancelled = "cancelled"
    disputed = "disputed"


class PaymentStatus(StrEnum):
    pending = "pending"
    confirmed = "confirmed"
    failed = "failed"
    refunded = "refunded"


class DeliveryStatus(StrEnum):
    pending = "pending"
    dispatched = "dispatched"
    in_transit = "in_transit"
    delivered = "delivered"
    confirmed = "confirmed"
    disputed = "disputed"


class OfferCreate(BaseModel):
    recipient_shop_id: str = Field(min_length=1)
    listing_id: str = Field(min_length=1)
    offer_type: OfferType
    cash_amount: float | None = Field(default=None, ge=0)
    offered_inventory_id: str | None = None
    message: str = Field(default="", max_length=2000)
    is_simulated: bool = True


class OfferUpdate(BaseModel):
    status: OfferStatus
    counter_cash_amount: float | None = Field(default=None, ge=0)
    counter_inventory_id: str | None = None


class OfferPublic(BaseModel):
    id: str
    offerer_shop_id: str
    recipient_shop_id: str
    listing_id: str
    offer_type: OfferType
    cash_amount: float | None
    offered_inventory_id: str | None
    message: str
    status: OfferStatus
    is_simulated: bool
    created_at: datetime
    updated_at: datetime


class PaymentStatusUpdate(BaseModel):
    status: PaymentStatus
    note: str = Field(default="", max_length=1000)


class DeliveryStatusUpdate(BaseModel):
    status: DeliveryStatus
    note: str = Field(default="", max_length=1000)
