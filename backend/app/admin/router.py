from fastapi import APIRouter, Depends, Request

from app.auth.dependencies import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/audit")
async def list_audit_records(
    request: Request,
    _admin: dict = Depends(require_admin),
) -> list[dict]:
    return await request.app.state.repositories.audit_logs.list()


@router.get("/offers")
async def list_admin_offers(
    request: Request,
    _admin: dict = Depends(require_admin),
) -> list[dict]:
    return await request.app.state.repositories.offers.list()


@router.get("/inventory")
async def list_admin_inventory(
    request: Request,
    _admin: dict = Depends(require_admin),
) -> list[dict]:
    return await request.app.state.repositories.inventory.list()
