"""Keyword (PostgreSQL full text), semantic (pgvector) and hybrid (reciprocal rank fusion) search."""

from psycopg import AsyncConnection

from src.config import get_settings
from src.llm import client as llm
from src.search.schemas import EntityHit, Facet, Hit, Mode, SearchResult

RRF_K = 60
HEADLINE = "'MaxFragments=2,MaxWords=18,MinWords=6,StartSel=««,StopSel=»»,FragmentDelimiter= … '"
FILTERS = """ and (%(sender)s::text is null or m.from_email = %(sender)s)
              and (%(year)s::int is null or extract(year from m.sent_at) = %(year)s)"""

KEYWORD = f"""
select m.id, m.subject, m.sent_at, m.from_email, m.from_name, ts_rank_cd(m.tsv, q) as score,
       ts_headline('english', left(m.body, 8000), q, {HEADLINE}) as snippet
from docs.messages m, websearch_to_tsquery('english', %(q)s) q
where m.case_id = %(c)s and m.tsv @@ q {FILTERS}
order by score desc, m.sent_at desc limit %(n)s"""

SEMANTIC = f"""
select m.id, m.subject, m.sent_at, m.from_email, m.from_name, 1 - (ch.embedding <=> %(v)s) as score,
       left(ch.text, 240) as snippet
from docs.chunks ch join docs.messages m on m.case_id = ch.case_id and m.id = ch.message_id
where ch.case_id = %(c)s and ch.embedding is not null {FILTERS}
order by ch.embedding <=> %(v)s limit %(n)s"""

COUNT = f"""select count(*) as n from docs.messages m, websearch_to_tsquery('english', %(q)s) q
            where m.case_id = %(c)s and m.tsv @@ q {FILTERS}"""
SENDERS = """select m.from_email as value, count(*) as count
             from docs.messages m, websearch_to_tsquery('english', %(q)s) q
             where m.case_id = %(c)s and m.tsv @@ q and m.from_email is not null
             group by 1 order by 2 desc limit 8"""
YEARS = """select extract(year from m.sent_at)::int::text as value, count(*) as count
           from docs.messages m, websearch_to_tsquery('english', %(q)s) q
           where m.case_id = %(c)s and m.tsv @@ q and m.sent_at is not null group by 1 order by 1"""
ENTITIES = """select id, kind, name, mentions from docs.entities
              where case_id = %(c)s and name ilike '%%' || %(q)s || '%%' order by mentions desc limit 8"""
HAS_VECTORS = "select exists(select 1 from docs.chunks where case_id = %(c)s and embedding is not null) as yes"


async def _rows(db: AsyncConnection, sql: str, params: dict) -> list[dict]:
    cur = await db.execute(sql, params)
    return await cur.fetchall()


def _fuse(*ranked: list[dict]) -> list[dict]:
    scores: dict[str, float] = {}
    best: dict[str, dict] = {}
    for rows in ranked:
        for rank, r in enumerate(rows):
            scores[r["id"]] = scores.get(r["id"], 0) + 1 / (RRF_K + rank + 1)
            best.setdefault(r["id"], r)       # keyword rows come first, so their highlighted snippet wins
    return [{**best[i], "score": s} for i, s in sorted(scores.items(), key=lambda kv: -kv[1])]


async def search(db: AsyncConnection, case_id: str, q: str, mode: Mode, sender: str | None,
                 year: int | None, limit: int) -> SearchResult:
    q = q.strip()
    params = {"c": case_id, "q": q, "sender": sender, "year": year, "n": max(1, min(limit, 100))}
    notice = None
    if mode != Mode.KEYWORD:
        has_vectors = (await _rows(db, HAS_VECTORS, params))[0]["yes"]
        if not (get_settings().llm_enabled and has_vectors):
            notice = "Semantic search needs GEMINI_API_KEY and an ingest run with embeddings; showing keyword results."
            mode = Mode.KEYWORD

    keyword = await _rows(db, KEYWORD, params) if mode != Mode.SEMANTIC else []
    semantic = []
    if mode != Mode.KEYWORD:
        params["v"] = str((await llm.embed([q]))[0])
        semantic = await _rows(db, SEMANTIC, params)
    rows = _fuse(keyword, semantic) if mode == Mode.HYBRID else (keyword or semantic)

    total = (await _rows(db, COUNT, params))[0]["n"]
    return SearchResult(
        query=q, mode=mode, notice=notice, total=total,
        hits=[Hit(**{**r, "id": "msg:" + r["id"], "subject": r["subject"] or "(no subject)",
                     "snippet": r["snippet"] or "", "score": float(r["score"])}) for r in rows[:params["n"]]],
        senders=[Facet(**r) for r in await _rows(db, SENDERS, params)],
        years=[Facet(**r) for r in await _rows(db, YEARS, params)],
        entities=[EntityHit(**{**r, "id": "ent:" + r["id"]}) for r in await _rows(db, ENTITIES, params)],
    )
