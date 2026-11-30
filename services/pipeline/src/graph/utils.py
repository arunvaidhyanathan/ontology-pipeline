"""Node ids are '<prefix>:<key>', for example person:jeff.skilling@enron.com or ent:ORG:dynegy."""

import hashlib
import re

from src.exceptions import AppError
from src.graph.constants import PREFIX, NodeType

_SUBJECT_PREFIX = re.compile(r"^\s*((re|fw|fwd)\s*:\s*)+", re.IGNORECASE)


def node_type(node_id: str) -> NodeType:
    prefix = node_id.split(":", 1)[0]
    if prefix not in PREFIX or ":" not in node_id:
        raise AppError(f"Unknown node id: {node_id}", "bad_node_id")
    return PREFIX[prefix]


def uid(case_id: str, node_id: str) -> str:
    return f"{case_id}|{node_id}"


def org_id(domain: str) -> str:
    return f"org:{domain}"


def person_id(email: str) -> str:
    return f"person:{email}"


def message_id(sha: str) -> str:
    return f"msg:{sha}"


def normalise_subject(subject: str) -> str:
    return _SUBJECT_PREFIX.sub("", subject or "").strip().lower()


def thread_id(subject: str) -> str | None:
    norm = normalise_subject(subject)
    if len(norm) < 4:
        return None  # "hi", "" and the like would join unrelated mail
    return "thread:" + hashlib.sha1(norm.encode()).hexdigest()[:16]


def entity_id(kind: str, name: str) -> str:
    return f"ent:{kind}:{name.lower()}"


def domain_of(email: str) -> str:
    return email.rsplit("@", 1)[-1]
