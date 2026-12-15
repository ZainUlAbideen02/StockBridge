from fastapi import APIRouter, Depends, Query, Request, status

from app.auth.dependencies import get_current_user
from app.core.exceptions import forbidden, not_found
from app.models import InventoryStatus, ShopStatus, UserRole
from app.repositories import resolve, utc_now
from app.schemas.inventory import InventoryCreate, InventoryPublic, InventoryUpdate

router = APIRouter(prefix="/inventory", tags=["inventory"])


async def _can_manage(request: Request, user: dict, listing: dict) -> bool:
    if user["role"] == UserRole.admin.value:
        return True
    shop = await resolve(
        request.app.state.repositories.shops.find_by_owner(user["id"])
    )
    return shop is not None and listing["shop_id"] == shop["id"]


@router.post("", response_model=InventoryPublic, status_code=status.HTTP_201_CREATED)
async def create_listing(
    payload: InventoryCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    repositories = request.app.state.repositories
    shop = await resolve(repositories.shops.find_by_owner(current_user["id"]))
    if shop is None:
        raise forbidden("An approved shop profile is required to create inventory listings")
    if shop["verification_status"] != ShopStatus.approved.value:
        raise forbidden("Only approved shops may create inventory listings")

    now = utc_now()
    data = payload.model_dump()
    data.update(
        {
            "shop_id": shop["id"],
            "condition": data["condition"].value,
            "listing_status": data["listing_status"].value,
            "created_at": now,
            "updated_at": now,
        }
    )
    return await resolve(repositories.inventory.create(data))


@router.get("", response_model=list[InventoryPublic])
async def list_inventory(
    request: Request,
    category: str | None = Query(default=None),
    location: str | None = Query(default=None),
    listing_status: InventoryStatus | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    current_user: dict = Depends(get_current_user),
) -> list[dict]:
    repositories = request.app.state.repositories
    own_shop = await resolve(repositories.shops.find_by_owner(current_user["id"]))
    own_shop_id = own_shop["id"] if own_shop else None

    def predicate(item: dict) -> bool:
        is_admin = current_user["role"] == UserRole.admin.value
        is_active = item["listing_status"] == InventoryStatus.active.value
        if not is_admin and not is_active:
            if own_shop_id is None or item["shop_id"] != own_shop_id:
                return False
        if category and item["category"].lower() != category.lower():
            return False
        if location and item["location"].lower() != location.lower():
            return False
        if listing_status and item["listing_status"] != listing_status.value:
            return False
        if min_price is not None and item["asking_price"] < min_price:
            return False
        if max_price is not None and item["asking_price"] > max_price:
            return False
        return True

    return await resolve(repositories.inventory.list(predicate))


@router.get("/{listing_id}", response_model=InventoryPublic)
async def get_listing(
    listing_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    listing = await resolve(
        request.app.state.repositories.inventory.get(listing_id)
    )
    if listing is None:
        raise not_found("Inventory listing")
    if current_user["role"] != UserRole.admin.value:
        shop = await resolve(
            request.app.state.repositories.shops.find_by_owner(current_user["id"])
        )
        owns_listing = shop is not None and listing["shop_id"] == shop["id"]
        if listing["listing_status"] != InventoryStatus.active.value and not owns_listing:
            raise not_found("Inventory listing")
    return listing


@router.put("/{listing_id}", response_model=InventoryPublic)
async def update_listing(
    listing_id: str,
    payload: InventoryUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> dict:
    repositories = request.app.state.repositories
    listing = await resolve(repositories.inventory.get(listing_id))
    if listing is None:
        raise not_found("Inventory listing")
    if not await _can_manage(request, current_user, listing):
        raise forbidden("You can only manage listings belonging to your approved shop")
    changes = {key: value for key, value in payload.model_dump().items() if value is not None}
    for key in ("condition", "listing_status"):
        if key in changes:
            changes[key] = changes[key].value
    updated = await resolve(repositories.inventory.update(listing_id, changes))
    if updated is None:
        raise not_found("Inventory listing")
    return updated


@router.delete("/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_listing(
    listing_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> None:
    repositories = request.app.state.repositories
    listing = await resolve(repositories.inventory.get(listing_id))
    if listing is None:
        raise not_found("Inventory listing")
    if not await _can_manage(request, current_user, listing):
        raise forbidden("You can only manage listings belonging to your approved shop")
    await resolve(repositories.inventory.delete(listing_id))
