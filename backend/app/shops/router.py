from fastapi import APIRouter, Depends, Request, status

from app.auth.dependencies import get_current_user, require_admin
from app.core.exceptions import StockBridgeHTTPException, not_found
from app.db.mongo_repositories import RepositoryDuplicateError
from app.models import ShopStatus
from app.repositories import utc_now
from app.schemas.shop import ShopCreate, ShopPublic, ShopUpdate

router = APIRouter(prefix="/shops", tags=["shops"])
admin_router = APIRouter(prefix="/admin/shops", tags=["admin"])


@router.post("", response_model=ShopPublic, status_code=status.HTTP_201_CREATED)
async def create_shop(
    payload: ShopCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    repositories = request.app.state.repositories
    if await repositories.shops.find_by_owner(current_user["id"]):
        raise StockBridgeHTTPException(
            status.HTTP_409_CONFLICT,
            "This account already has a shop profile",
        )
    now = utc_now()
    try:
        return await repositories.shops.create(
                {
                    "owner_user_id": current_user["id"],
                    "shop_name": payload.shop_name.strip(),
                    "owner_contact": payload.owner_contact.strip(),
                    "location": payload.location.strip(),
                    "business_category": payload.business_category.strip(),
                    "verification_status": ShopStatus.pending.value,
                    "is_simulated": payload.is_simulated,
                    "created_at": now,
                    "updated_at": now,
                }
        )
    except RepositoryDuplicateError as exc:
        raise StockBridgeHTTPException(
            status.HTTP_409_CONFLICT,
            f"A shop for that {exc.field} already exists",
        ) from None


@router.get("/me", response_model=ShopPublic)
async def get_my_shop(
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    shop = await request.app.state.repositories.shops.find_by_owner(current_user["id"])
    if shop is None:
        raise not_found("Shop")
    return shop


@router.put("/me", response_model=ShopPublic)
async def update_my_shop(
    payload: ShopUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    repositories = request.app.state.repositories
    shop = await repositories.shops.find_by_owner(current_user["id"])
    if shop is None:
        raise not_found("Shop")
    changes = {key: value for key, value in payload.model_dump().items() if value is not None}
    updated = await repositories.shops.update(shop["id"], changes)
    if updated is None:
        raise not_found("Shop")
    return updated


@router.get("/admin", response_model=list[ShopPublic])
async def list_shops_admin(
    request: Request,
    _admin: dict = Depends(require_admin),
) -> list[dict]:
    return await request.app.state.repositories.shops.list()


@router.patch("/admin/{shop_id}/approve", response_model=ShopPublic)
async def approve_shop(
    shop_id: str,
    request: Request,
    _admin: dict = Depends(require_admin),
) -> dict:
    return await _set_shop_status(request, shop_id, ShopStatus.approved)


@router.patch("/admin/{shop_id}/reject", response_model=ShopPublic)
async def reject_shop(
    shop_id: str,
    request: Request,
    _admin: dict = Depends(require_admin),
) -> dict:
    return await _set_shop_status(request, shop_id, ShopStatus.rejected)


@router.patch("/admin/{shop_id}/suspend", response_model=ShopPublic)
async def suspend_shop(
    shop_id: str,
    request: Request,
    _admin: dict = Depends(require_admin),
) -> dict:
    return await _set_shop_status(request, shop_id, ShopStatus.suspended)


@admin_router.get("", response_model=list[ShopPublic])
async def list_shops_admin_alias(
    request: Request,
    _admin: dict = Depends(require_admin),
) -> list[dict]:
    return await request.app.state.repositories.shops.list()


@admin_router.patch("/{shop_id}/{action}", response_model=ShopPublic)
async def set_shop_status_alias(
    shop_id: str,
    action: str,
    request: Request,
    _admin: dict = Depends(require_admin),
) -> dict:
    try:
        status_value = ShopStatus(action)
    except ValueError:
        raise StockBridgeHTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Shop status must be approved, rejected, or suspended",
        ) from None
    if status_value == ShopStatus.pending:
        raise StockBridgeHTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Shop status must be approved, rejected, or suspended",
        )
    return await _set_shop_status(request, shop_id, status_value)


async def _set_shop_status(request: Request, shop_id: str, status: ShopStatus) -> dict:
    shop = await request.app.state.repositories.shops.update(
            shop_id,
            {"verification_status": status.value},
    )
    if shop is None:
        raise not_found("Shop")
    await request.app.state.repositories.audit_logs.create(
            {
                "action": f"shop_{status.value}",
                "target_type": "shop",
                "target_id": shop_id,
                "details": {"verification_status": status.value},
                "is_simulated": True,
            }
    )
    return shop
