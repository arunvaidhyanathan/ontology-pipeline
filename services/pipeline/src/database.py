"""PostgreSQL pool. One pool per process; one transaction per request via Depends(get_db)."""

from collections.abc import AsyncIterator

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from src.config import get_settings

_pool: AsyncConnectionPool | None = None


async def _configure(conn: AsyncConnection) -> None:
    from pgvector.psycopg import register_vector_async
    await register_vector_async(conn)


async def open_pool() -> AsyncConnectionPool:
    global _pool
    _pool = AsyncConnectionPool(get_settings().db_conninfo, min_size=1, max_size=10, open=False,
                                kwargs={"row_factory": dict_row}, configure=_configure)
    try:
        await _pool.open(wait=True, timeout=10)
    except Exception as e:  # PoolTimeout hides the reason; say what to check
        s = get_settings()
        raise RuntimeError(
            f"Cannot use PostgreSQL at {s.db_host}:{s.db_port} as {s.db_user}/{s.db_name}. "
            "Check DB_* in .env, then run 'make infra && make migrate'.") from e
    return _pool


async def close_pool() -> None:
    if _pool is not None:
        await _pool.close()


def pool() -> AsyncConnectionPool:
    assert _pool is not None, "database pool not opened"
    return _pool


async def get_db() -> AsyncIterator[AsyncConnection]:
    """Request-scoped connection inside a transaction: commits on success, rolls back on error."""
    async with pool().connection() as conn, conn.transaction():
        yield conn
