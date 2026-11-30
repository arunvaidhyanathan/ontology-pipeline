"""Graph use cases: overview, drill-down, node detail, path, find."""

from psycopg import AsyncConnection

from src.exceptions import AppError, NotFound
from src.graph.constants import EXPANSIONS, MAX_LIMIT, NodeType
from src.graph.repository import GraphRepository
from src.graph.schemas import GraphNode, GraphPayload, NodeDetail
from src.graph.utils import node_type


def _limit(n: int) -> int:
    return max(1, min(n, MAX_LIMIT))


async def overview(repo: GraphRepository, case_id: str, limit: int) -> GraphPayload:
    return await repo.overview(case_id, _limit(limit))


async def expand(repo: GraphRepository, case_id: str, node_id: str, rel: str | None, limit: int) -> GraphPayload:
    kind = node_type(node_id)
    allowed = EXPANSIONS[kind]
    rel = rel or allowed[0]
    if rel not in allowed:
        raise AppError(f"{kind} can expand to: {', '.join(allowed)}", "bad_expansion")
    return await repo.expand(case_id, node_id, kind, rel, _limit(limit))


async def detail(repo: GraphRepository, db: AsyncConnection, case_id: str, node_id: str) -> NodeDetail:
    kind = node_type(node_id)
    found = await repo.node(case_id, node_id)
    if found is None:
        raise NotFound("Node not found in this case")
    node, degree = found
    out = NodeDetail(node=node, degree=degree)
    if kind == NodeType.MESSAGE:
        cur = await db.execute("select body from docs.messages where case_id = %s and id = %s",
                               (case_id, node_id.removeprefix("msg:")))
        row = await cur.fetchone()
        out.body = row["body"] if row else None
    elif kind in (NodeType.PERSON, NodeType.ENTITY):
        out.recent = await _recent(db, case_id, kind, node_id)
    return out


async def _recent(db: AsyncConnection, case_id: str, kind: NodeType, node_id: str) -> list[dict]:
    if kind == NodeType.PERSON:
        sql = """select id, subject, sent_at, from_email from docs.messages
                 where case_id = %s and (from_email = %s or %s = any(to_emails))
                 order by sent_at desc nulls last limit 8"""
        email = node_id.removeprefix("person:")
        args = (case_id, email, email)
    else:
        sql = """select m.id, m.subject, m.sent_at, m.from_email from docs.message_entities x
                 join docs.messages m on m.case_id = x.case_id and m.id = x.message_id
                 where x.case_id = %s and x.entity_id = %s order by m.sent_at desc nulls last limit 8"""
        args = (case_id, node_id.removeprefix("ent:"))
    cur = await db.execute(sql, args)
    return [{**r, "id": "msg:" + r["id"]} for r in await cur.fetchall()]


async def path(repo: GraphRepository, case_id: str, source: str, target: str) -> GraphPayload:
    node_type(source), node_type(target)
    return await repo.path(case_id, source, target)


async def find(repo: GraphRepository, case_id: str, q: str, limit: int) -> list[GraphNode]:
    q = q.strip()
    if len(q) < 2:
        return []
    return await repo.find(case_id, q, _limit(limit))
