import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.service import decode_access_token
from app.core.exceptions import forbidden, unauthorized
from app.models import UserRole
from app.repositories import resolve

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None:
        raise unauthorized()

    settings = request.app.state.settings
    try:
        payload = decode_access_token(credentials.credentials, settings)
    except (jwt.PyJWTError, RuntimeError):
        raise unauthorized() from None

    repositories = request.app.state.repositories
    user = await resolve(repositories.users.get(payload["sub"]))
    if user is None or not user.get("is_active", True):
        raise unauthorized()
    return user


def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != UserRole.admin.value:
        raise forbidden("Administrator access required")
    return current_user
