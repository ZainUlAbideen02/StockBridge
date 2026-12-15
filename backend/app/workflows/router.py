from fastapi import APIRouter, Depends, Request, status

from app.auth.dependencies import get_current_user
from app.core.exceptions import forbidden, not_found
from app.models import ShopStatus
from app.repositories import utc_now
from app.schemas.workflows import (
    DeliveryStatusUpdate,
    OfferCreate,
    OfferPublic,
    OfferStatus,
    OfferUpdate,
    PaymentStatusUpdate,
)

offers_router = APIRouter(prefix="/offers", tags=["offers"])
payments_router = APIRouter(prefix="/payments", tags=["payments"])
deliveries_router = APIRouter(prefix="/delivery", tags=["delivery"])


async def _approved_shop(request: Request, user: dict) -> dict:
    shop = await request.app.state.repositories.shops.find_by_owner(user["id"])
    if shop is None:
        raise forbidden("An approved shop profile is required")
    if shop["verification_status"] != ShopStatus.approved.value:
        raise forbidden("Only approved shops may participate in offers")
    return shop


@offers_router.post("", response_model=OfferPublic, status_code=status.HTTP_201_CREATED)
async def create_offer(
    payload: OfferCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    shop = await _approved_shop(request, current_user)
    listing = await request.app.state.repositories.inventory.get(payload.listing_id)
    if listing is None:
        raise not_found("Inventory listing")
    if listing["shop_id"] == shop["id"]:
        raise forbidden("You cannot create an offer on your own listing")
    recipient = await request.app.state.repositories.shops.get(payload.recipient_shop_id)
    if recipient is None or recipient["verification_status"] != ShopStatus.approved.value:
        raise forbidden("The recipient shop is not approved")

    now = utc_now()
    offer = await request.app.state.repositories.offers.create(
        {
            "offerer_shop_id": shop["id"],
            "recipient_shop_id": payload.recipient_shop_id,
            "listing_id": payload.listing_id,
            "offer_type": payload.offer_type.value,
            "cash_amount": payload.cash_amount,
            "offered_inventory_id": payload.offered_inventory_id,
            "message": payload.message,
            "status": OfferStatus.pending.value,
            "is_simulated": payload.is_simulated,
            "created_at": now,
            "updated_at": now,
        }
    )
    await request.app.state.repositories.audit_logs.create(
        {
            "actor_user_id": current_user["id"],
            "action": "offer_created",
            "target_type": "offer",
            "target_id": offer["id"],
            "details": {"offer_type": payload.offer_type.value},
            "is_simulated": True,
        }
    )
    return offer


@offers_router.get("")
async def list_offers(
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    offers = await request.app.state.repositories.offers.list()
    if current_user["role"] == "admin":
        return offers
    if shop is None:
        return []
    return [
        offer
        for offer in offers
        if offer["offerer_shop_id"] == shop["id"]
        or offer["recipient_shop_id"] == shop["id"]
    ]


@offers_router.patch("/{offer_id}")
async def update_offer(
    offer_id: str,
    payload: OfferUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    offer = await request.app.state.repositories.offers.get(offer_id)
    if offer is None:
        raise not_found("Offer")
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    is_participant = shop and (
        offer["offerer_shop_id"] == shop["id"]
        or offer["recipient_shop_id"] == shop["id"]
    )
    if current_user["role"] != "admin" and not is_participant:
        raise forbidden("Only offer participants or admins may update this offer")
    changes = {
        "status": payload.status.value,
        "counter_cash_amount": payload.counter_cash_amount,
        "counter_inventory_id": payload.counter_inventory_id,
    }
    updated = await request.app.state.repositories.offers.update(offer_id, changes)
    if updated is None:
        raise not_found("Offer")

    if payload.status == OfferStatus.accepted:
        now = utc_now()
        await request.app.state.repositories.payments.create(
            {
                "offer_id": offer_id,
                "status": "pending",
                "is_simulated": True,
                "note": "Simulated payment workflow",
                "created_at": now,
                "updated_at": now,
            }
        )
        await request.app.state.repositories.deliveries.create(
            {
                "offer_id": offer_id,
                "status": "pending",
                "is_simulated": True,
                "note": "Simulated delivery workflow",
                "created_at": now,
                "updated_at": now,
            }
        )
    return updated


@offers_router.patch("/{offer_id}/dispute")
async def dispute_offer(
    offer_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    offer = await request.app.state.repositories.offers.get(offer_id)
    if offer is None:
        raise not_found("Offer")
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    participant = shop and (
        offer["offerer_shop_id"] == shop["id"]
        or offer["recipient_shop_id"] == shop["id"]
    )
    if current_user["role"] != "admin" and not participant:
        raise forbidden("Only offer participants or admins may dispute this offer")
    updated = await request.app.state.repositories.offers.update(
        offer_id,
        {"status": OfferStatus.disputed.value},
    )
    if updated is None:
        raise not_found("Offer")
    return updated


@payments_router.get("")
async def list_payments(
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    payments = await request.app.state.repositories.payments.list()
    if current_user["role"] == "admin":
        return payments
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    if shop is None:
        return []
    visible_offer_ids = set()
    offers = await request.app.state.repositories.offers.list()
    for offer in offers:
        if shop["id"] in (offer["offerer_shop_id"], offer["recipient_shop_id"]):
            visible_offer_ids.add(offer["id"])
    return [payment for payment in payments if payment["offer_id"] in visible_offer_ids]


@payments_router.patch("/{payment_id}")
async def update_payment(
    payment_id: str,
    payload: PaymentStatusUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    payment = await request.app.state.repositories.payments.get(payment_id)
    if payment is None:
        raise not_found("Payment")
    offer = await request.app.state.repositories.offers.get(payment["offer_id"])
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    participant = bool(
        shop
        and offer
        and shop["id"] in (offer["offerer_shop_id"], offer["recipient_shop_id"])
    )
    if current_user["role"] != "admin" and not participant:
        raise forbidden("Only offer participants or admins may update payment status")
    updated = await request.app.state.repositories.payments.update(
        payment_id,
        {"status": payload.status.value, "note": payload.note},
    )
    if updated is None:
        raise not_found("Payment")
    return updated


@deliveries_router.get("")
async def list_deliveries(
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    deliveries = await request.app.state.repositories.deliveries.list()
    if current_user["role"] == "admin":
        return deliveries
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    if shop is None:
        return []
    visible_offer_ids = set()
    offers = await request.app.state.repositories.offers.list()
    for offer in offers:
        if shop["id"] in (offer["offerer_shop_id"], offer["recipient_shop_id"]):
            visible_offer_ids.add(offer["id"])
    return [delivery for delivery in deliveries if delivery["offer_id"] in visible_offer_ids]


@deliveries_router.patch("/{delivery_id}")
async def update_delivery(
    delivery_id: str,
    payload: DeliveryStatusUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    delivery = await request.app.state.repositories.deliveries.get(delivery_id)
    if delivery is None:
        raise not_found("Delivery")
    offer = await request.app.state.repositories.offers.get(delivery["offer_id"])
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    participant = bool(
        shop
        and offer
        and shop["id"] in (offer["offerer_shop_id"], offer["recipient_shop_id"])
    )
    if current_user["role"] != "admin" and not participant:
        raise forbidden("Only offer participants or admins may update delivery status")
    updated = await request.app.state.repositories.deliveries.update(
        delivery_id,
        {"status": payload.status.value, "note": payload.note},
    )
    if updated is None:
        raise not_found("Delivery")
    return updated
