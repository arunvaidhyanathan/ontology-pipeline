from typing import Annotated

from fastapi import APIRouter, Depends, status
from psycopg import AsyncConnection

from src.auth import service
from src.auth.dependencies import CurrentUser, require
from src.auth.schemas import LoginRequest, Principal, RoleOut, TokenOut, UserCreate, UserOut
from src.database import get_db

router = APIRouter()
Db = Annotated[AsyncConnection, Depends(get_db)]


@router.post("/login", response_model=TokenOut)
async def login(body: LoginRequest, db: Db) -> TokenOut:
    return await service.login(db, body.username, body.password)


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser, db: Db) -> UserOut:
    return await service.get_user(db, user.username)


@router.get("/roles", response_model=list[RoleOut])
async def roles(_: CurrentUser, db: Db) -> list[RoleOut]:
    return await service.list_roles(db)


@router.get("/users", response_model=list[UserOut])
async def users(_: Annotated[Principal, Depends(require("ADMIN"))], db: Db) -> list[UserOut]:
    return await service.list_users(db)


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(body: UserCreate, _: Annotated[Principal, Depends(require("ADMIN"))], db: Db) -> UserOut:
    return await service.create_user(db, body)
