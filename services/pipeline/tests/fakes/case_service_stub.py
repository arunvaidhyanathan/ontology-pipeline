# ruff: noqa: E501  (dev-only stand-in; long literal rows read better unwrapped)
"""Stand-in for case-service (Spring Boot) when Java is not available, e.g. for UI work offline.

Same endpoints and JSON shapes; the BPMN is walked by a small state table instead of Flowable.
Run: uvicorn tests.fakes.case_service_stub:app --port 8002
"""

import uuid
from datetime import UTC, datetime

import jwt
import psycopg
from fastapi import FastAPI, Header, HTTPException
from psycopg.rows import dict_row
from pydantic import BaseModel

from src.config import get_settings

app = FastAPI(title="case-service stub")
TASKS = {
    "approveLegalBasis": ("Approve legal basis", "CASE_MANAGER", "Check the legal basis reference before any data is collected.",
                          [("approve", "Approve", False), ("reject", "Reject", True)]),
    "confirmCollection": ("Confirm collection complete", "CASE_MANAGER", "Ingestion finished. Confirm the collection, or collect more data.",
                          [("complete", "Collection complete", False), ("more", "Collect more", False)]),
    "reviewSignOff": ("Review sign-off", "COUNSEL", "Review the graph and search results, then sign off or send back.",
                      [("sign_off", "Sign off", False), ("reopen", "Reopen collection", True)]),
    "closeCase": ("Close case", "CASE_MANAGER", "Close the case.", [("close", "Close case", False)]),
    "archiveCase": ("Archive case", "CASE_MANAGER", "Archive the closed case.", [("archive", "Archive", False)]),
}
# (task, outcome) -> (new state or None, next task or None, waiting message or None)
FLOW = {
    ("approveLegalBasis", "approve"): ("OPEN", None, "SourceStarted"),
    ("approveLegalBasis", "reject"): ("CLOSED", None, None),
    ("confirmCollection", "complete"): ("REVIEW", "reviewSignOff", None),
    ("confirmCollection", "more"): (None, None, "SourceStarted"),
    ("reviewSignOff", "sign_off"): (None, "closeCase", None),
    ("reviewSignOff", "reopen"): ("COLLECTING", None, "SourceStarted"),
    ("closeCase", "close"): ("CLOSED", "archiveCase", None),
    ("archiveCase", "archive"): ("ARCHIVED", None, None),
}
STATE: dict[str, dict] = {}   # case id -> {"task": key|None, "task_id": str, "waiting": msg|None}


def _db():
    return psycopg.connect(get_settings().db_conninfo, row_factory=dict_row, autocommit=True)


def _who(authorization: str | None) -> dict:
    try:
        s = get_settings()
        return jwt.decode((authorization or "").removeprefix("Bearer "), s.jwt_secret, algorithms=["HS256"],
                          issuer=s.jwt_issuer)
    except jwt.PyJWTError as e:
        raise HTTPException(401, "Sign in first") from e


def _case(db, cid):
    row = db.execute("""select c.*, (select count(*) from docs.messages m where m.case_id = c.id) messages,
                        (select count(*) from docs.entities e where e.case_id = c.id) entities
                        from app.cases c where c.id = %s""", (cid,)).fetchone()
    if not row:
        raise HTTPException(404, "Case not found")
    return {"id": str(row["id"]), "name": row["name"], "description": row["description"],
            "legalBasisRef": row["legal_basis_ref"], "status": row["status"], "createdBy": row["created_by"],
            "createdAt": row["created_at"].isoformat(), "updatedAt": row["updated_at"].isoformat(),
            "messages": row["messages"], "entities": row["entities"]}


def _event(db, cid, type_, actor, state=None, task=None, outcome=None, reason=None):
    db.execute("insert into app.case_events (case_id, event_key, type, state, task_key, outcome, reason, actor) "
               "values (%s,%s,%s,%s,%s,%s,%s,%s)", (cid, str(uuid.uuid4()), type_, state, task, outcome, reason, actor))
    if state:
        db.execute("update app.cases set status = %s, updated_at = now() where id = %s", (state, cid))


def _set_task(cid, key):
    STATE[cid] = {"task": key, "task_id": str(uuid.uuid4()) if key else None, "waiting": None}


def _view(db, cid, roles):
    c = _case(db, cid)
    st = STATE.setdefault(cid, {"task": None, "task_id": None, "waiting": None})
    tasks = []
    if st["task"]:
        name, role, desc, outs = TASKS[st["task"]]
        tasks = [{"id": st["task_id"], "key": st["task"], "name": name, "description": desc, "role": role,
                  "canAct": "ADMIN" in roles or role in roles, "caseId": cid,
                  "outcomes": [{"id": i, "label": label, "requiresReason": r} for i, label, r in outs]}]
    hist = db.execute("select * from app.case_events where case_id = %s order by at, id", (cid,)).fetchall()
    return {"status": c["status"], "running": True, "states": ["DRAFT", "OPEN", "COLLECTING", "REVIEW", "CLOSED", "ARCHIVED"],
            "tasks": tasks, "waitingFor": [st["waiting"]] if st["waiting"] else [],
            "history": [{"type": h["type"], "state": h["state"], "task": h["task_key"], "outcome": h["outcome"],
                         "reason": h["reason"], "actor": h["actor"], "at": h["at"].isoformat()} for h in hist]}


class NewCase(BaseModel):
    name: str
    description: str = ""
    legalBasisRef: str


class Decision(BaseModel):
    outcome: str
    reason: str | None = None


class Event(BaseModel):
    type: str


@app.get("/api/cases")
def list_cases(authorization: str | None = Header(None)):
    _who(authorization)
    with _db() as db:
        ids = [r["id"] for r in db.execute("select id from app.cases order by created_at desc").fetchall()]
        return [_case(db, i) for i in ids]


@app.post("/api/cases", status_code=201)
def create(body: NewCase, authorization: str | None = Header(None)):
    who = _who(authorization)
    with _db() as db:
        cid = str(db.execute("insert into app.cases (name, description, legal_basis_ref, created_by) values (%s,%s,%s,%s) "
                             "returning id", (body.name, body.description, body.legalBasisRef, who["sub"])).fetchone()["id"])
        _event(db, cid, "STATE_CHANGED", who["sub"], state="DRAFT")
        _set_task(cid, "approveLegalBasis")
        return _case(db, cid)


@app.get("/api/cases/{cid}")
def get(cid: str, authorization: str | None = Header(None)):
    _who(authorization)
    with _db() as db:
        return _case(db, cid)


@app.get("/api/cases/{cid}/workflow")
def workflow(cid: str, authorization: str | None = Header(None)):
    who = _who(authorization)
    with _db() as db:
        return _view(db, cid, who["roles"])


@app.post("/api/cases/{cid}/tasks/{task_id}/complete")
def complete(cid: str, task_id: str, body: Decision, authorization: str | None = Header(None)):
    who = _who(authorization)
    st = STATE.get(cid) or {}
    if st.get("task_id") != task_id:
        raise HTTPException(404, "Task not found")
    with _db() as db:
        _event(db, cid, "TASK_COMPLETED", who["sub"], task=st["task"], outcome=body.outcome, reason=body.reason)
        state, nxt, waiting = FLOW[(st["task"], body.outcome)]
        if state:
            _event(db, cid, "STATE_CHANGED", who["sub"], state=state)
        _set_task(cid, nxt)
        STATE[cid]["waiting"] = waiting
        return _view(db, cid, who["roles"])


@app.post("/api/cases/{cid}/events")
def event(cid: str, body: Event, authorization: str | None = Header(None)):
    _who(authorization)
    st = STATE.setdefault(cid, {"task": None, "task_id": None, "waiting": None})
    msg = {"SOURCE_STARTED": "SourceStarted", "INGESTION_COMPLETED": "IngestionCompleted"}[body.type]
    if st["waiting"] != msg:
        return {"accepted": False}
    with _db() as db:
        _event(db, cid, "SIGNAL", "pipeline-api", outcome=body.type)
        if msg == "SourceStarted":
            _event(db, cid, "STATE_CHANGED", "pipeline-api", state="COLLECTING")
            STATE[cid] = {"task": None, "task_id": None, "waiting": "IngestionCompleted"}
        else:
            _set_task(cid, "confirmCollection")
    return {"accepted": True, "at": datetime.now(UTC).isoformat()}
