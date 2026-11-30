"""The declared ontology (ontology/ediscovery.yaml) joined with live counts for a case."""

from functools import lru_cache

import yaml
from psycopg import AsyncConnection

from src.config import REPO_ROOT
from src.graph.repository import GraphRepository
from src.ontology.schemas import Ontology, OntologyClass, OntologyRelation

FILE = REPO_ROOT / "ontology" / "ediscovery.yaml"


@lru_cache
def _declared() -> dict:
    return yaml.safe_load(FILE.read_text())


async def ontology(repo: GraphRepository, db: AsyncConnection, case_id: str | None) -> Ontology:
    spec = _declared()
    counts = await repo.counts(case_id)
    kinds: dict[str, int] = {}
    if case_id:
        cur = await db.execute("select kind, count(*)::int as n from docs.entities where case_id = %s group by kind",
                               (case_id,))
        kinds = {r["kind"]: r["n"] for r in await cur.fetchall()}
    return Ontology(
        name=spec["name"], version=spec["version"], entity_kinds=kinds,
        classes=[OntologyClass(**c, count=counts.nodes.get(c["id"], 0)) for c in spec["classes"]],
        relations=[OntologyRelation(id=r["id"], source=r["from"], target=r["to"], description=r["description"],
                                    count=counts.relations.get(r["id"], 0)) for r in spec["relations"]],
    )
