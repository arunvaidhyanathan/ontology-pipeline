from pydantic import BaseModel


class OntologyClass(BaseModel):
    id: str
    label: str
    color: str
    level: int
    description: str
    key: str
    kinds: list[str] = []
    count: int = 0


class OntologyRelation(BaseModel):
    id: str
    source: str
    target: str
    description: str
    count: int = 0


class Ontology(BaseModel):
    name: str
    version: int
    classes: list[OntologyClass]
    relations: list[OntologyRelation]
    entity_kinds: dict[str, int] = {}
