"""Ingest one Enron mailbox, then exercise every read endpoint on the result."""

import pytest

pytestmark = pytest.mark.asyncio(loop_scope="session")


@pytest.fixture(scope="session")
async def ingested(client, token, case_id):
    h = {"Authorization": f"Bearer {token}"}
    r = await client.post(f"/api/v1/cases/{case_id}/ingest", headers=h,
                          json={"mailboxes": ["skilling-j"], "max_messages": 1500})
    assert r.status_code == 202, r.text
    runs = (await client.get(f"/api/v1/cases/{case_id}/ingest/runs", headers=h)).json()
    assert runs[0]["status"] == "DONE", runs[0]
    return h, runs[0]


async def test_run_counts(ingested):
    _, run = ingested
    assert 500 < run["messages"] <= 1500   # copies of one email in several folders load once
    assert run["entities"] > 1000
    assert run["progress"] == 100 and run["total"] == run["processed"] == 1500
    assert "new messages" in run["detail"]


async def test_overview_and_drill_down(client, case_id, ingested):
    h, _ = ingested
    base = f"/api/v1/cases/{case_id}/graph"
    overview = (await client.get(f"{base}/overview", headers=h)).json()
    assert overview["nodes"][0]["id"] == "org:enron.com"
    people = (await client.get(f"{base}/expand", headers=h, params={"node": "org:enron.com"})).json()
    assert any(n["id"] == "person:jeff.skilling@enron.com" for n in people["nodes"])
    me = (await client.get(f"{base}/expand", headers=h,
                           params={"node": "person:jeff.skilling@enron.com", "rel": "messages", "limit": 5})).json()
    msg = next(n for n in me["nodes"] if n["type"] == "Message")
    detail = (await client.get(f"{base}/node", headers=h, params={"id": msg["id"]})).json()
    assert detail["body"] is not None
    ents = (await client.get(f"{base}/expand", headers=h,
                             params={"node": "person:jeff.skilling@enron.com", "rel": "entities"})).json()
    assert any(n["type"] == "Entity" for n in ents["nodes"])


async def test_bad_expansion_is_rejected(client, case_id, ingested):
    h, _ = ingested
    r = await client.get(f"/api/v1/cases/{case_id}/graph/expand", headers=h,
                         params={"node": "org:enron.com", "rel": "messages"})
    assert r.status_code == 400


async def test_keyword_search(client, case_id, ingested):
    h, _ = ingested
    r = (await client.get(f"/api/v1/cases/{case_id}/search", headers=h, params={"q": "california power"})).json()
    assert r["mode"] == "keyword"          # no Gemini key in tests
    assert r["notice"]
    assert r["total"] > 0 and "««" in r["hits"][0]["snippet"]


async def test_ontology_counts(client, case_id, ingested):
    h, _ = ingested
    o = (await client.get("/api/v1/ontology", headers=h, params={"case_id": case_id})).json()
    counts = {c["id"]: c["count"] for c in o["classes"]}
    run = ingested[1]
    assert counts["Message"] == run["messages"] and counts["Person"] > 100
