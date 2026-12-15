from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.auth.dependencies import get_current_user
from app.auth.service import create_access_token, hash_password, verify_password
from app.core.exceptions import StockBridgeHTTPException, unauthorized
from app.db.mongo_repositories import RepositoryDuplicateError
from app.models import UserRole
from app.repositories import resolve, utc_now
from app.schemas.auth import Token, UserPublic, UserRegister

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, request: Request) -> dict:
    repositories = request.app.state.repositories
    if await resolve(repositories.users.find_by_email(payload.email)):
        raise StockBridgeHTTPException(
            status.HTTP_409_CONFLICT,
            "An account with that email already exists",
        )
    if await resolve(repositories.users.find_by_username(payload.username)):
        raise StockBridgeHTTPException(
            status.HTTP_409_CONFLICT,
            "An account with that username already exists",
        )

    now = utc_now()
    try:
        user = await resolve(
            repositories.users.create(
                {
                    "username": payload.username,
                    "email": payload.email,
                    "password_hash": hash_password(payload.password),
                    "role": UserRole.user.value,
                    "is_active": True,
                    "created_at": now,
                    "updated_at": now,
                }
            )
        )
    except RepositoryDuplicateError as exc:
        raise StockBridgeHTTPException(
            status.HTTP_409_CONFLICT,
            f"An account with that {exc.field} already exists",
        ) from None
    return user


@router.post("/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    request: Request = None,
) -> Token:
    repositories = request.app.state.repositories
    identifier = form_data.username.strip().lower()
    user = await resolve(repositories.users.find_by_email(identifier))
    if user is None:
        user = await resolve(repositories.users.find_by_username(identifier))

    if user is None or not verify_password(form_data.password, user["password_hash"]):
        raise unauthorized("Invalid username or password")

    try:
        access_token = create_access_token(user["id"], user["role"], request.app.state.settings)
    except RuntimeError:
        raise StockBridgeHTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Authentication is not configured",
        ) from None
    return Token(access_token=access_token)


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: dict = Depends(get_current_user)) -> dict:
    return current_user
