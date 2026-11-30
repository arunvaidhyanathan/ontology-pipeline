from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    id: UUID
    username: str
    display_name: str
    roles: list[str]
    active: bool = True
    created_at: datetime | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class RoleOut(BaseModel):
    code: str
    name: str
    description: str


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=100, pattern=r"^[a-z0-9._-]+$")
    display_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=200)
    roles: list[str] = Field(min_length=1)


class Principal(BaseModel):
    """Who is calling, decoded from the bearer token."""
    username: str
    name: str
    roles: list[str]

    def has(self, *roles: str) -> bool:
        return "ADMIN" in self.roles or any(r in self.roles for r in roles)
