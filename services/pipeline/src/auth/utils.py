"""Token and password helpers. HS256 so case-service (Spring) can verify with the same secret."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from src.config import get_settings


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(10)).decode()


def issue_token(username: str, name: str, roles: list[str], ttl_minutes: int | None = None) -> str:
    s = get_settings()
    now = datetime.now(UTC)
    claims = {"sub": username, "name": name, "roles": roles, "iss": s.jwt_issuer,
              "iat": now, "exp": now + timedelta(minutes=ttl_minutes or s.jwt_ttl_minutes)}
    return jwt.encode(claims, s.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    s = get_settings()
    return jwt.decode(token, s.jwt_secret, algorithms=["HS256"], issuer=s.jwt_issuer)


def system_token() -> str:
    """Short-lived token the pipeline uses when it signals case-service."""
    return issue_token("pipeline-api", "Pipeline", ["SYSTEM"], ttl_minutes=5)
