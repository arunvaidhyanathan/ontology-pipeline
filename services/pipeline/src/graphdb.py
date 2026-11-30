"""Neo4j async driver, opened once; constraints applied on startup."""

from pathlib import Path

from neo4j import AsyncDriver, AsyncGraphDatabase

from src.config import REPO_ROOT, get_settings

_driver: AsyncDriver | None = None
CONSTRAINTS = REPO_ROOT / "graphdb" / "constraints.cypher"


async def open_driver() -> AsyncDriver:
    global _driver
    s = get_settings()
    _driver = AsyncGraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))
    try:
        await _driver.verify_connectivity()
    except Exception as e:
        raise RuntimeError(f"Cannot reach Neo4j at {s.neo4j_uri} as {s.neo4j_user}. "
                           "Check NEO4J_* in .env, then run 'make infra'.") from e
    await apply_constraints(_driver, CONSTRAINTS)
    return _driver


async def apply_constraints(driver: AsyncDriver, path: Path) -> None:
    lines = [ln for ln in path.read_text().splitlines() if ln.strip() and not ln.strip().startswith("//")]
    for statement in " ".join(lines).split(";"):
        if statement.strip():
            await driver.execute_query(statement)


async def close_driver() -> None:
    if _driver is not None:
        await _driver.close()


def driver() -> AsyncDriver:
    assert _driver is not None, "neo4j driver not opened"
    return _driver
