"""All Cypher lives here. Nodes carry id, caseId, uid, label and weight; see graphdb/constraints.cypher."""

from typing import Any, Protocol

from neo4j import AsyncDriver

from src.graph.constants import PATH_RELS, NodeType
from src.graph.schemas import Counts, GraphEdge, GraphNode, GraphPayload


class GraphRepository(Protocol):
    async def write_nodes(self, case_id: str, label: NodeType, rows: list[dict]) -> None: ...
    async def write_edges(self, case_id: str, rel: str, src: NodeType, dst: NodeType, rows: list[dict]) -> None: ...
    async def overview(self, case_id: str, limit: int) -> GraphPayload: ...
    async def expand(self, case_id: str, node_id: str, kind: NodeType, rel: str, limit: int) -> GraphPayload: ...
    async def node(self, case_id: str, node_id: str) -> tuple[GraphNode, dict[str, int]] | None: ...
    async def path(self, case_id: str, source: str, target: str) -> GraphPayload: ...
    async def find(self, case_id: str, q: str, limit: int) -> list[GraphNode]: ...
    async def counts(self, case_id: str | None) -> Counts: ...
    async def clear(self, case_id: str) -> None: ...


def _node(n: Any) -> GraphNode:
    props = dict(n)
    label = next(iter(n.labels))
    for k in ("uid", "caseId", "id", "label", "weight"):
        props.pop(k, None)
    return GraphNode(id=n["id"], type=NodeType(label), label=n.get("label") or n["id"],
                     weight=n.get("weight") or 1, props=props)


def _edge(r: Any) -> GraphEdge:
    props = dict(r)
    a, b = r.start_node["id"], r.end_node["id"]
    return GraphEdge(id=f"{r.type}:{a}->{b}", source=a, target=b, type=r.type,
                     weight=props.pop("count", 1) or 1, props=props)


class Neo4jGraphRepository:
    def __init__(self, driver: AsyncDriver):
        self.driver = driver

    async def _q(self, cypher: str, **params) -> list:
        records, _, _ = await self.driver.execute_query(cypher, params)
        return records

    # ---- writes (batched with UNWIND) ------------------------------------------------------

    async def write_nodes(self, case_id: str, label: NodeType, rows: list[dict]) -> None:
        if rows:
            await self._q(f"""
                UNWIND $rows AS r
                MERGE (n:{label.value} {{uid: $case + '|' + r.id}})
                SET n += r.props, n.id = r.id, n.caseId = $case""", case=case_id, rows=rows)

    async def write_edges(self, case_id: str, rel: str, src: NodeType, dst: NodeType, rows: list[dict]) -> None:
        if rows:
            await self._q(f"""
                UNWIND $rows AS r
                MATCH (a:{src.value} {{uid: $case + '|' + r.a}})
                MATCH (b:{dst.value} {{uid: $case + '|' + r.b}})
                MERGE (a)-[e:{rel}]->(b)
                SET e += r.props""", case=case_id, rows=rows)

    async def clear(self, case_id: str) -> None:
        # CALL ... IN TRANSACTIONS needs an auto-commit transaction, so use session.run.
        async with self.driver.session() as session:
            result = await session.run("""
                MATCH (n {caseId: $case})
                CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 5000 ROWS""", case=case_id)
            await result.consume()

    # ---- reads -------------------------------------------------------------------------------

    async def overview(self, case_id: str, limit: int) -> GraphPayload:
        recs = await self._q("""
            MATCH (o:Organization {caseId: $case})
            WITH o ORDER BY o.weight DESC LIMIT $limit
            WITH collect(o) AS orgs
            UNWIND orgs AS a
            OPTIONAL MATCH (a)-[e:COMMUNICATES]->(b) WHERE b IN orgs
            RETURN orgs, collect(e) AS edges""", case=case_id, limit=limit)
        if not recs:
            return GraphPayload(nodes=[], edges=[])
        return GraphPayload(nodes=[_node(n) for n in recs[0]["orgs"]],
                            edges=[_edge(e) for e in recs[0]["edges"] if e is not None])

    async def expand(self, case_id: str, node_id: str, kind: NodeType, rel: str, limit: int) -> GraphPayload:
        uid = f"{case_id}|{node_id}"
        cypher = EXPAND[(kind, rel)]
        recs = await self._q(cypher, uid=uid, limit=limit)
        nodes: dict[str, GraphNode] = {}
        edges: dict[str, GraphEdge] = {}
        for rec in recs:
            for n in rec["nodes"]:
                if n is not None:
                    nodes.setdefault(n["id"], _node(n))
            for e in rec["edges"]:
                if e is not None:
                    edge = _edge(e)
                    edges.setdefault(edge.id, edge)
            for v in rec.get("virtual") or []:
                edge = GraphEdge(id=f"{v['type']}:{v['a']}->{v['b']}", source=v["a"], target=v["b"],
                                 type=v["type"], weight=v["w"])
                edges.setdefault(edge.id, edge)
        keep = set(nodes)
        return GraphPayload(nodes=list(nodes.values()), focus=node_id,
                            edges=[e for e in edges.values() if e.source in keep and e.target in keep],
                            truncated=len(nodes) > limit)

    async def node(self, case_id: str, node_id: str):
        recs = await self._q("""
            MATCH (n {uid: $uid})
            OPTIONAL MATCH (n)-[r]-()
            WITH n, type(r) AS t, count(r) AS c
            RETURN n, collect([t, c]) AS degree""", uid=f"{case_id}|{node_id}")
        if not recs:
            return None
        degree = {t: c for t, c in recs[0]["degree"] if t is not None}
        return _node(recs[0]["n"]), degree

    async def path(self, case_id: str, source: str, target: str) -> GraphPayload:
        recs = await self._q(f"""
            MATCH (a {{uid: $a}}), (b {{uid: $b}})
            MATCH p = shortestPath((a)-[:{PATH_RELS}*..6]-(b))
            RETURN nodes(p) AS nodes, relationships(p) AS edges""",
                             a=f"{case_id}|{source}", b=f"{case_id}|{target}")
        if not recs:
            return GraphPayload(nodes=[], edges=[])
        return GraphPayload(nodes=[_node(n) for n in recs[0]["nodes"]],
                            edges=[_edge(e) for e in recs[0]["edges"]], focus=source)

    async def find(self, case_id: str, q: str, limit: int) -> list[GraphNode]:
        recs = await self._q("""
            MATCH (n {caseId: $case})
            WHERE (n:Person OR n:Organization OR n:Entity) AND toLower(n.label) CONTAINS toLower($q)
            RETURN n ORDER BY n.weight DESC LIMIT $limit""", case=case_id, q=q, limit=limit)
        return [_node(r["n"]) for r in recs]

    async def counts(self, case_id: str | None) -> Counts:
        where = "WHERE n.caseId = $case" if case_id else ""
        nodes = await self._q(f"MATCH (n) {where} RETURN labels(n)[0] AS k, count(*) AS c", case=case_id)
        rels = await self._q(f"MATCH (n)-[r]->() {where} RETURN type(r) AS k, count(*) AS c", case=case_id)
        return Counts(nodes={r["k"]: r["c"] for r in nodes}, relations={r["k"]: r["c"] for r in rels})


# Each query returns rows of {nodes: [...], edges: [...], virtual?: [{a, b, type, w}]}.
# Neo4j 5 rejects a RETURN expression that mixes an aggregate with a plain value ("implicit grouping"),
# so every collect() is finished in a WITH before lists are joined.
EXPAND: dict[tuple[NodeType, str], str] = {
    (NodeType.ORGANIZATION, "people"): """
        MATCH (o:Organization {uid: $uid})<-[w:WORKS_AT]-(p:Person)
        WITH o, p, w ORDER BY p.weight DESC LIMIT $limit
        WITH o, collect(p) AS people, collect(w) AS works
        CALL (people) {
          UNWIND people AS a
          OPTIONAL MATCH (a)-[e:EMAILED]->(b) WHERE b IN people
          RETURN collect(e) AS emailed
        }
        RETURN [o] + people AS nodes, works + emailed AS edges""",
    (NodeType.PERSON, "people"): """
        MATCH (p:Person {uid: $uid})
        OPTIONAL MATCH (p)-[w:WORKS_AT]->(o:Organization)
        CALL (p) {
          MATCH (p)-[e:EMAILED]-(q:Person)
          WITH q, e ORDER BY e.count DESC LIMIT $limit
          RETURN collect(q) AS qs, collect(e) AS es
        }
        RETURN [p, o] + qs AS nodes, [w] + es AS edges""",
    (NodeType.PERSON, "messages"): """
        MATCH (p:Person {uid: $uid})
        CALL (p) {
          MATCH (p)-[r:SENT|RECEIVED]-(m:Message)
          WITH m, r ORDER BY m.sentAt DESC LIMIT $limit
          RETURN collect(m) AS ms, collect(r) AS rs
        }
        RETURN [p] + ms AS nodes, rs AS edges""",
    (NodeType.PERSON, "entities"): """
        MATCH (p:Person {uid: $uid})
        CALL (p) {
          MATCH (p)-[:SENT]->(:Message)-[x:MENTIONS]->(e:Entity)
          WITH e, sum(x.count) AS w ORDER BY w DESC LIMIT $limit
          RETURN collect(e) AS es, collect({b: e.id, w: w}) AS ws
        }
        RETURN [p] + es AS nodes, [] AS edges,
               [x IN ws | {a: p.id, b: x.b, type: 'MENTIONS', w: x.w}] AS virtual""",
    (NodeType.MESSAGE, "all"): """
        MATCH (m:Message {uid: $uid})
        CALL (m) { OPTIONAL MATCH (s:Person)-[se:SENT]->(m) RETURN collect(s) AS ss, collect(se) AS ses }
        CALL (m) { OPTIONAL MATCH (m)-[re:RECEIVED]->(t:Person)
                   WITH t, re LIMIT $limit RETURN collect(t) AS ts, collect(re) AS res }
        CALL (m) { OPTIONAL MATCH (m)-[ie:IN_THREAD]->(th:Thread) RETURN collect(th) AS ths, collect(ie) AS ies }
        CALL (m) { OPTIONAL MATCH (m)-[me:MENTIONS]->(e:Entity)
                   WITH e, me ORDER BY me.count DESC LIMIT $limit RETURN collect(e) AS es, collect(me) AS mes }
        RETURN [m] + ss + ths + ts + es AS nodes, ses + ies + res + mes AS edges""",
    (NodeType.THREAD, "messages"): """
        MATCH (th:Thread {uid: $uid})
        CALL (th) {
          MATCH (th)<-[ie:IN_THREAD]-(m:Message)
          WITH m, ie ORDER BY m.sentAt LIMIT $limit
          OPTIONAL MATCH (s:Person)-[se:SENT]->(m)
          RETURN collect(m) AS ms, collect(DISTINCT s) AS ss, collect(ie) AS ies, collect(se) AS ses
        }
        RETURN [th] + ms + ss AS nodes, ies + ses AS edges""",
    (NodeType.ENTITY, "entities"): """
        MATCH (e:Entity {uid: $uid})
        CALL (e) {
          MATCH (e)-[c:CO_MENTIONED]-(f:Entity)
          WITH f, c ORDER BY c.count DESC LIMIT $limit
          RETURN collect(f) AS fs, collect(c) AS cs
        }
        RETURN [e] + fs AS nodes, cs AS edges""",
    (NodeType.ENTITY, "messages"): """
        MATCH (e:Entity {uid: $uid})
        CALL (e) {
          MATCH (e)<-[x:MENTIONS]-(m:Message)
          WITH m, x ORDER BY x.count DESC, m.sentAt DESC LIMIT $limit
          RETURN collect(m) AS ms, collect(x) AS xs
        }
        RETURN [e] + ms AS nodes, xs AS edges""",
    (NodeType.ENTITY, "people"): """
        MATCH (e:Entity {uid: $uid})
        CALL (e) {
          MATCH (e)<-[x:MENTIONS]-(:Message)<-[:SENT]-(p:Person)
          WITH p, sum(x.count) AS w ORDER BY w DESC LIMIT $limit
          RETURN collect(p) AS ps, collect({a: p.id, w: w}) AS ws
        }
        RETURN [e] + ps AS nodes, [] AS edges,
               [x IN ws | {a: x.a, b: e.id, type: 'MENTIONS', w: x.w}] AS virtual""",
}
