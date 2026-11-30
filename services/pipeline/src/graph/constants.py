from enum import StrEnum


class NodeType(StrEnum):
    ORGANIZATION = "Organization"
    PERSON = "Person"
    MESSAGE = "Message"
    THREAD = "Thread"
    ENTITY = "Entity"


PREFIX = {"org": NodeType.ORGANIZATION, "person": NodeType.PERSON, "msg": NodeType.MESSAGE,
          "thread": NodeType.THREAD, "ent": NodeType.ENTITY}

# What "expand" can return for each node type. The first one is the default.
EXPANSIONS: dict[NodeType, tuple[str, ...]] = {
    NodeType.ORGANIZATION: ("people",),
    NodeType.PERSON: ("people", "entities", "messages"),
    NodeType.MESSAGE: ("all",),
    NodeType.THREAD: ("messages",),
    NodeType.ENTITY: ("entities", "messages", "people"),
}
MAX_LIMIT = 200
PATH_RELS = "EMAILED|WORKS_AT|SENT|RECEIVED|MENTIONS"
