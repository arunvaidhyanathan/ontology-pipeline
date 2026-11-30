"""SQL for ingest runs, messages, entities, chunks, and the aggregates the graph is built from."""

from psycopg import AsyncConnection

from src.graph.utils import entity_id


async def case_exists(db: AsyncConnection, case_id: str) -> bool:
    cur = await db.execute("select 1 from app.cases where id = %s", (case_id,))
    return await cur.fetchone() is not None


async def running_run(db: AsyncConnection, case_id: str) -> bool:
    cur = await db.execute("select 1 from docs.ingest_runs where case_id = %s and status = 'RUNNING'", (case_id,))
    return await cur.fetchone() is not None


async def create_run(db: AsyncConnection, case_id: str, mailboxes: list[str], max_messages: int, user: str) -> dict:
    cur = await db.execute(
        "insert into docs.ingest_runs (case_id, mailboxes, max_messages, started_by) values (%s, %s, %s, %s) "
        "returning *", (case_id, mailboxes, max_messages, user))
    return await cur.fetchone()


async def update_run(db: AsyncConnection, run_id: str, **fields) -> None:
    sets = ", ".join(f"{k} = %({k})s" for k in fields)
    await db.execute(f"update docs.ingest_runs set {sets} where id = %(id)s", {**fields, "id": run_id})


async def list_runs(db: AsyncConnection, case_id: str) -> list[dict]:
    cur = await db.execute("select * from docs.ingest_runs where case_id = %s order by started_at desc limit 20",
                           (case_id,))
    return await cur.fetchall()


async def reset_case(db: AsyncConnection, case_id: str) -> None:
    await db.execute("delete from docs.messages where case_id = %s", (case_id,))
    await db.execute("delete from docs.entities where case_id = %s", (case_id,))


async def insert_messages(db: AsyncConnection, case_id: str, batch: list[dict]) -> list[dict]:
    """Returns the rows that were new (re-runs skip messages already loaded)."""
    cur = await db.execute("select id from docs.messages where case_id = %s and id = any(%s)",
                           (case_id, [m["id"] for m in batch]))
    seen = {r["id"] for r in await cur.fetchall()}
    fresh = list({m["id"]: m for m in batch if m["id"] not in seen}.values())
    async with db.cursor() as c:
        await c.executemany(
            """insert into docs.messages (case_id, id, mailbox, folder, path, message_id, sent_at, subject,
                 from_email, from_name, to_emails, cc_emails, bcc_emails, body)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict do nothing""",
            [(case_id, m["id"], m["mailbox"], m["folder"], m["path"], m.get("message_id"), m.get("date"),
              (m.get("subject") or "")[:1000], (m.get("from") or {}).get("email"), (m.get("from") or {}).get("name"),
              [p["email"] for p in m["to"]], [p["email"] for p in m["cc"]], [p["email"] for p in m["bcc"]],
              m.get("body", "").replace("\x00", "")) for m in fresh])
    return fresh


Found = list[tuple[str, str, int]]  # (kind, name, count)


async def insert_entities(db: AsyncConnection, case_id: str, pairs: list[tuple[str, Found]]) -> int:
    """pairs: (message sha, [(kind, name, count)]). Returns the number of message-entity links."""
    totals: dict[str, list] = {}
    links = []
    for msg, ents in pairs:
        for kind, name, count in ents:
            eid = entity_id(kind, name).removeprefix("ent:")
            totals.setdefault(eid, [kind, name, 0])[2] += count
            links.append((case_id, msg, eid, count))
    async with db.cursor() as c:
        await c.executemany(
            """insert into docs.entities (case_id, id, kind, name, mentions) values (%s, %s, %s, %s, %s)
               on conflict (case_id, id) do update set mentions = docs.entities.mentions + excluded.mentions""",
            [(case_id, eid, k, n, cnt) for eid, (k, n, cnt) in totals.items()])
        await c.executemany(
            """insert into docs.message_entities (case_id, message_id, entity_id, mentions)
               values (%s, %s, %s, %s) on conflict do nothing""", links)
    return len(links)


async def insert_chunks(db: AsyncConnection, case_id: str, rows: list[tuple[str, str, list[float] | None]]) -> None:
    async with db.cursor() as cur:
        await cur.executemany(
            "insert into docs.chunks (case_id, message_id, seq, text, embedding) values (%s, %s, 0, %s, %s) "
            "on conflict (case_id, message_id, seq) do update set text = excluded.text, embedding = excluded.embedding",
            [(case_id, mid, text, vec) for mid, text, vec in rows])


# ---- aggregates for the graph projection (Postgres is the source of truth) -------------------

PEOPLE = """
with parties as (
  select from_email as email, from_name as name, 1 as sent, 0 as received
  from docs.messages where case_id = %(c)s and from_email is not null
  union all
  select unnest(to_emails || cc_emails || bcc_emails), null, 0, 1
  from docs.messages where case_id = %(c)s
)
select email, mode() within group (order by name) filter (where name is not null) as name,
       sum(sent)::int as sent, sum(received)::int as received
from parties group by email"""

MESSAGES = """
select id, subject, sent_at, from_email, to_emails, cc_emails, bcc_emails
from docs.messages where case_id = %(c)s"""

EMAILED = """
select m.from_email as a, r.email as b, count(*)::int as count, min(m.sent_at) as first, max(m.sent_at) as last
from docs.messages m cross join lateral unnest(m.to_emails || m.cc_emails || m.bcc_emails) as r(email)
where m.case_id = %(c)s and m.from_email is not null and r.email <> m.from_email
group by 1, 2"""

COMMUNICATES = """
select split_part(m.from_email, '@', 2) as a, split_part(r.email, '@', 2) as b, count(*)::int as count
from docs.messages m cross join lateral unnest(m.to_emails || m.cc_emails || m.bcc_emails) as r(email)
where m.case_id = %(c)s and m.from_email is not null
group by 1, 2 having split_part(m.from_email, '@', 2) <> split_part(r.email, '@', 2)"""

ENTITIES = "select id, kind, name, mentions from docs.entities where case_id = %(c)s"

MENTIONS = "select message_id, entity_id, mentions from docs.message_entities where case_id = %(c)s"

CO_MENTIONED = """
with strong as (select id from docs.entities where case_id = %(c)s and mentions >= 3)
select x.entity_id as a, y.entity_id as b, count(*)::int as count
from docs.message_entities x
join docs.message_entities y on y.case_id = x.case_id and y.message_id = x.message_id and x.entity_id < y.entity_id
where x.case_id = %(c)s and x.entity_id in (select id from strong) and y.entity_id in (select id from strong)
group by 1, 2 having count(*) >= 2 order by count desc limit 20000"""


async def fetch(db: AsyncConnection, sql: str, case_id: str) -> list[dict]:
    cur = await db.execute(sql, {"c": case_id})
    return await cur.fetchall()
