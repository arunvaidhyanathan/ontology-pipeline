"""Login and user management. SQL lives here because the module is small; roles come from Liquibase."""

from psycopg import AsyncConnection

from src.auth.exceptions import InvalidCredentials
from src.auth.schemas import RoleOut, TokenOut, UserCreate, UserOut
from src.auth.utils import hash_password, issue_token, verify_password
from src.config import get_settings
from src.exceptions import Conflict, NotFound

USER_SQL = """
select u.id, u.username, u.display_name, u.password_hash, u.active, u.created_at,
       coalesce(array_agg(r.role_code order by r.role_code) filter (where r.role_code is not null), '{}') as roles
from app.users u left join app.user_roles r on r.user_id = u.id
"""


async def login(db: AsyncConnection, username: str, password: str) -> TokenOut:
    cur = await db.execute(USER_SQL + " where u.username = %s group by u.id", (username.strip().lower(),))
    row = await cur.fetchone()
    # Same error for unknown user, wrong password and inactive user.
    if row is None or not row["active"] or not verify_password(password, row["password_hash"]):
        raise InvalidCredentials()
    user = UserOut(**row)
    token = issue_token(user.username, user.display_name, user.roles)
    return TokenOut(access_token=token, expires_in=get_settings().jwt_ttl_minutes * 60, user=user)


async def get_user(db: AsyncConnection, username: str) -> UserOut:
    cur = await db.execute(USER_SQL + " where u.username = %s group by u.id", (username,))
    row = await cur.fetchone()
    if row is None:
        raise NotFound("User not found")
    return UserOut(**row)


async def list_users(db: AsyncConnection) -> list[UserOut]:
    cur = await db.execute(USER_SQL + " group by u.id order by u.username")
    return [UserOut(**r) for r in await cur.fetchall()]


async def list_roles(db: AsyncConnection) -> list[RoleOut]:
    cur = await db.execute("select code, name, description from app.roles order by code")
    return [RoleOut(**r) for r in await cur.fetchall()]


async def create_user(db: AsyncConnection, body: UserCreate) -> UserOut:
    known = {r.code for r in await list_roles(db)}
    unknown = set(body.roles) - known
    if unknown:
        raise NotFound(f"Unknown roles: {', '.join(sorted(unknown))}")
    cur = await db.execute(
        "insert into app.users (username, display_name, password_hash) values (%s, %s, %s) "
        "on conflict (username) do nothing returning id",
        (body.username, body.display_name, hash_password(body.password)))
    row = await cur.fetchone()
    if row is None:
        raise Conflict("Username already exists")
    for role in body.roles:
        await db.execute("insert into app.user_roles (user_id, role_code) values (%s, %s)", (row["id"], role))
    return await get_user(db, body.username)
