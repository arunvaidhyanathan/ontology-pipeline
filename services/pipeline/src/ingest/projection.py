"""Builds the Neo4j graph for a case from the PostgreSQL aggregates (Postgres stays the source of truth)."""

from collections import defaultdict
from collections.abc import Awaitable, Callable

from psycopg import AsyncConnection

from src.graph.constants import NodeType as T
from src.graph.repository import GraphRepository
from src.graph.utils import domain_of, normalise_subject, org_id, person_id, thread_id
from src.ingest import repository as sql
from src.ingest.constants import GRAPH_BATCH


def _iso(ts) -> str | None:
    return ts.isoformat() if ts else None


async def _write_nodes(repo: GraphRepository, case_id: str, label: T, rows: list[dict]) -> None:
    for i in range(0, len(rows), GRAPH_BATCH):
        await repo.write_nodes(case_id, label, rows[i:i + GRAPH_BATCH])


async def _write_edges(repo: GraphRepository, case_id: str, rel: str, a: T, b: T, rows: list[dict]) -> None:
    for i in range(0, len(rows), GRAPH_BATCH):
        await repo.write_edges(case_id, rel, a, b, rows[i:i + GRAPH_BATCH])


Step = Callable[[int, int, str], Awaitable[None]]
STEPS = 6


async def _noop(done: int, steps: int, what: str) -> None:
    return None


async def project(db: AsyncConnection, repo: GraphRepository, case_id: str, on_step: Step = _noop) -> dict[str, int]:
    """Writes the graph in six steps; on_step(done, total, what) reports each one."""
    await on_step(0, STEPS, "people and organizations")
    people = await sql.fetch(db, sql.PEOPLE, case_id)
    orgs: dict[str, dict] = defaultdict(lambda: {"people": 0, "messages": 0})
    for p in people:
        o = orgs[domain_of(p["email"])]
        o["people"] += 1
        o["messages"] += p["sent"] + p["received"]

    await _write_nodes(repo, case_id, T.ORGANIZATION, [
        {"id": org_id(d), "props": {"label": d, "domain": d, "weight": v["messages"], **v}} for d, v in orgs.items()])
    await _write_nodes(repo, case_id, T.PERSON, [
        {"id": person_id(p["email"]), "props": {"label": p["name"] or p["email"], "email": p["email"],
                                                 "name": p["name"], "sent": p["sent"], "received": p["received"],
                                                 "weight": p["sent"] + p["received"]}} for p in people])
    await _write_edges(repo, case_id, "WORKS_AT", T.PERSON, T.ORGANIZATION, [
        {"a": person_id(p["email"]), "b": org_id(domain_of(p["email"])), "props": {}} for p in people])

    await on_step(1, STEPS, "messages and threads")
    messages = await sql.fetch(db, sql.MESSAGES, case_id)
    threads: dict[str, dict] = {}
    msg_rows, sent, received, in_thread = [], [], [], []
    for m in messages:
        mid = "msg:" + m["id"]
        recipients = [("to", e) for e in m["to_emails"]] + [("cc", e) for e in m["cc_emails"]] + \
                     [("bcc", e) for e in m["bcc_emails"]]
        msg_rows.append({"id": mid, "props": {"label": m["subject"] or "(no subject)", "subject": m["subject"],
                                              "sentAt": _iso(m["sent_at"]), "from": m["from_email"],
                                              "recipients": len(recipients), "weight": 1 + len(recipients)}})
        if m["from_email"]:
            sent.append({"a": person_id(m["from_email"]), "b": mid, "props": {}})
        received += [{"a": mid, "b": person_id(e), "props": {"field": f}} for f, e in recipients]
        tid = thread_id(m["subject"])
        if tid:
            t = threads.setdefault(tid, {"label": normalise_subject(m["subject"]), "messages": 0, "ids": []})
            t["messages"] += 1
            t["ids"].append(mid)
    threads = {k: v for k, v in threads.items() if v["messages"] >= 2}
    for tid, t in threads.items():
        in_thread += [{"a": mid, "b": tid, "props": {}} for mid in t["ids"]]

    await _write_nodes(repo, case_id, T.MESSAGE, msg_rows)
    await _write_nodes(repo, case_id, T.THREAD, [
        {"id": tid, "props": {"label": t["label"], "messages": t["messages"], "weight": t["messages"]}}
        for tid, t in threads.items()])
    await _write_edges(repo, case_id, "SENT", T.PERSON, T.MESSAGE, sent)
    await _write_edges(repo, case_id, "RECEIVED", T.MESSAGE, T.PERSON, received)
    await _write_edges(repo, case_id, "IN_THREAD", T.MESSAGE, T.THREAD, in_thread)

    await on_step(2, STEPS, "who emailed whom")
    emailed = await sql.fetch(db, sql.EMAILED, case_id)
    await _write_edges(repo, case_id, "EMAILED", T.PERSON, T.PERSON, [
        {"a": person_id(r["a"]), "b": person_id(r["b"]),
         "props": {"count": r["count"], "first": _iso(r["first"]), "last": _iso(r["last"])}} for r in emailed])
    comm = await sql.fetch(db, sql.COMMUNICATES, case_id)
    await _write_edges(repo, case_id, "COMMUNICATES", T.ORGANIZATION, T.ORGANIZATION, [
        {"a": org_id(r["a"]), "b": org_id(r["b"]), "props": {"count": r["count"]}} for r in comm])

    await on_step(3, STEPS, "named entities")
    entities = await sql.fetch(db, sql.ENTITIES, case_id)
    await _write_nodes(repo, case_id, T.ENTITY, [
        {"id": "ent:" + e["id"], "props": {"label": e["name"], "name": e["name"], "kind": e["kind"],
                                            "mentions": e["mentions"], "weight": e["mentions"]}} for e in entities])
    await on_step(4, STEPS, "mentions")
    mentions = await sql.fetch(db, sql.MENTIONS, case_id)
    await _write_edges(repo, case_id, "MENTIONS", T.MESSAGE, T.ENTITY, [
        {"a": "msg:" + r["message_id"], "b": "ent:" + r["entity_id"], "props": {"count": r["mentions"]}}
        for r in mentions])
    await on_step(5, STEPS, "entities named together")
    co = await sql.fetch(db, sql.CO_MENTIONED, case_id)
    await _write_edges(repo, case_id, "CO_MENTIONED", T.ENTITY, T.ENTITY, [
        {"a": "ent:" + r["a"], "b": "ent:" + r["b"], "props": {"count": r["count"]}} for r in co])

    await on_step(6, STEPS, "done")
    return {"organizations": len(orgs), "people": len(people), "messages": len(msg_rows), "threads": len(threads),
            "entities": len(entities), "emailed": len(emailed), "co_mentioned": len(co)}
