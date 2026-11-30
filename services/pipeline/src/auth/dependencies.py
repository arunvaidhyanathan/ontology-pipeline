from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth.schemas import Principal
from src.auth.utils import decode_token
from src.exceptions import Forbidden, Unauthorized

_bearer = HTTPBearer(auto_error=False)


async def current_principal(
        creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> Principal:
    if creds is None:
        raise Unauthorized("Sign in first")
    try:
        claims = decode_token(creds.credentials)
    except jwt.PyJWTError as e:
        raise Unauthorized("Session expired or invalid, sign in again") from e
    return Principal(username=claims["sub"], name=claims.get("name", claims["sub"]), roles=claims.get("roles", []))


def require(*roles: str):
    """Dependency factory: the caller needs one of these roles (ADMIN always passes)."""
    async def check(p: Annotated[Principal, Depends(current_principal)]) -> Principal:
        if not p.has(*roles):
            raise Forbidden(f"Needs one of the roles: {', '.join(roles)}")
        return p
    return check


CurrentUser = Annotated[Principal, Depends(current_principal)]
