// Neo4j schema for the case graph (works on Community edition).
// Every node has id (e.g. "person:jeff.skilling@enron.com"), caseId, and uid = caseId + "|" + id.
// Applied by pipeline-api on startup (idempotent); can also be pasted into Neo4j Browser.
CREATE CONSTRAINT org_uid IF NOT EXISTS FOR (n:Organization) REQUIRE n.uid IS UNIQUE;
CREATE CONSTRAINT person_uid IF NOT EXISTS FOR (n:Person) REQUIRE n.uid IS UNIQUE;
CREATE CONSTRAINT message_uid IF NOT EXISTS FOR (n:Message) REQUIRE n.uid IS UNIQUE;
CREATE CONSTRAINT thread_uid IF NOT EXISTS FOR (n:Thread) REQUIRE n.uid IS UNIQUE;
CREATE CONSTRAINT entity_uid IF NOT EXISTS FOR (n:Entity) REQUIRE n.uid IS UNIQUE;
CREATE INDEX entity_case_kind IF NOT EXISTS FOR (n:Entity) ON (n.caseId, n.kind);
CREATE INDEX person_case IF NOT EXISTS FOR (n:Person) ON (n.caseId);
CREATE INDEX org_case IF NOT EXISTS FOR (n:Organization) ON (n.caseId);
