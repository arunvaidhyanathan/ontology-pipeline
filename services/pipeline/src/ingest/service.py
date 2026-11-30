"""Ingest use case: parse -> PostgreSQL -> entities -> embeddings -> Neo4j projection -> signal workflow."""

import logging
from datetime import UTC, datetime

from psycopg import AsyncConnection

from src.auth.schemas import Principal
from src.config import get_settings
from src.database import pool
from src.events import client as events
from src.exceptions import Conflict, NotFound
from src.graph.repository import GraphRepository
from src.ingest import extract, parser, projection
from src.ingest import repository as sql
from src.ingest.constants import BATCH, BODY_CHARS_FOR_EMBED, EMBED_BATCH
from src.ingest.schemas import IngestRequest, IngestRun, Mailbox
from src.llm import client as llm

log = logging.getLogger(__name__)
PARSE_PCT = 5      # progress bar: parsing ends here
EXTRACT_PCT = 85   # entities and vectors end here; the graph fills the rest


def mailboxes() -> list[Mailbox]:
    return [Mailbox(name=n, folders=f) for n, f in parser.list_mailboxes()]


async def start(db: AsyncConnection, case_id: str, body: IngestRequest, user: Principal) -> IngestRun:
    if not await sql.case_exists(db, case_id):
        raise NotFound("Case not found")
    if await sql.running_run(db, case_id):
        raise Conflict("An ingest is already running for this case")
    known = {m.name for m in mailboxes()}
    missing = [m for m in body.mailboxes if m not in known]
    if missing:
        raise NotFound(f"Unknown mailboxes: {', '.join(missing)}")
    # Own connection, committed now: the background task updates this row before the request transaction ends.
    async with pool().connection() as conn:
        row = await sql.create_run(conn, case_id, body.mailboxes, body.max_messages, user.username)
    return IngestRun(**row)


async def runs(db: AsyncConnection, case_id: str) -> list[IngestRun]:
    return [IngestRun(**r) for r in await sql.list_runs(db, case_id)]


async def _progress(run_id: str, **fields) -> None:
    async with pool().connection() as conn:
        await sql.update_run(conn, run_id, **fields)


async def run(run_id: str, case_id: str, body: IngestRequest, repo: GraphRepository) -> None:
    """Runs after the HTTP response. Each batch commits on its own so progress is visible."""
    await events.signal(case_id, "SOURCE_STARTED")
    jsonl = None
    try:
        if body.reset:
            async with pool().connection() as conn:
                await sql.reset_case(conn, case_id)
            await repo.clear(case_id)

        await _progress(run_id, stage="parse", progress=1, detail="Parsing mail files")
        jsonl = await parser.parse_to_file(body.mailboxes, body.max_messages)
        files = parser.count_lines(jsonl)

        total = entities = embedded = processed = 0
        await _progress(run_id, stage="extract", total=files, progress=PARSE_PCT,
                        detail=f"Parsed {files:,} files; extracting entities")
        for batch in parser.read_batches(jsonl, BATCH):
            async with pool().connection() as conn, conn.transaction():
                fresh = await sql.insert_messages(conn, case_id, batch)
                texts = [extract.clean_body(m.get("body", "")) for m in fresh]
                found = await extract.extract(texts)
                pairs = [(m["id"], e) for m, e in zip(fresh, found, strict=True)]
                entities += await sql.insert_entities(conn, case_id, pairs)
                embedded += await _embed(conn, case_id, fresh, texts)
            total += len(fresh)
            processed += len(batch)
            pct = PARSE_PCT + round((EXTRACT_PCT - PARSE_PCT) * processed / max(files, 1))
            await _progress(run_id, messages=total, entities=entities, embedded=embedded, processed=processed,
                            progress=pct, detail=f"Entities and vectors: {processed:,} of {files:,} files")

        await _progress(run_id, stage="graph", progress=EXTRACT_PCT, detail="Building the graph")

        async def on_step(done: int, steps: int, what: str) -> None:
            pct = EXTRACT_PCT + round((99 - EXTRACT_PCT) * done / steps)
            await _progress(run_id, progress=pct, detail=f"Graph: {what}")

        async with pool().connection() as conn:
            stats = await projection.project(conn, repo, case_id, on_step)
        log.info("case %s projected: %s", case_id, stats)

        await _progress(run_id, status="DONE", stage="done", progress=100, finished_at=datetime.now(UTC),
                        detail=f"{total:,} new messages, {stats['people']:,} people, {stats['entities']:,} entities")
        await events.signal(case_id, "INGESTION_COMPLETED")
    except Exception as e:  # the run row is the user's only window into a background failure
        log.exception("ingest %s failed", run_id)
        await _progress(run_id, status="FAILED", error=str(e)[:2000], finished_at=datetime.now(UTC))
    finally:
        if jsonl is not None:
            jsonl.unlink(missing_ok=True)


async def _embed(conn: AsyncConnection, case_id: str, fresh: list[dict], texts: list[str]) -> int:
    rows = [(m["id"], f"{m.get('subject') or ''}\n{t}"[:BODY_CHARS_FOR_EMBED])
            for m, t in zip(fresh, texts, strict=True)]
    if not get_settings().llm_enabled:
        await sql.insert_chunks(conn, case_id, [(mid, text, None) for mid, text in rows])
        return 0
    out = []
    for i in range(0, len(rows), EMBED_BATCH):
        part = rows[i:i + EMBED_BATCH]
        vectors = await llm.embed([text for _, text in part])
        out += [(mid, text, vec) for (mid, text), vec in zip(part, vectors, strict=True)]
    await sql.insert_chunks(conn, case_id, out)
    return len(out)
