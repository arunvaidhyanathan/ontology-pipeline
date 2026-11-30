from typing import Any

from pydantic import BaseModel

from src.graph.constants import NodeType


class GraphNode(BaseModel):
    id: str
    type: NodeType
    label: str
    weight: float = 1
    props: dict[str, Any] = {}


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: str
    weight: float = 1
    props: dict[str, Any] = {}


class GraphPayload(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    focus: str | None = None
    truncated: bool = False


class NodeDetail(BaseModel):
    node: GraphNode
    degree: dict[str, int]
    body: str | None = None
    recent: list[dict[str, Any]] = []


class Counts(BaseModel):
    nodes: dict[str, int]
    relations: dict[str, int]
