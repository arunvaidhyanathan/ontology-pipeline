# ontology-pipeline

E-discovery proof of concept. It turns a mail collection (Enron maildir) into a PostgreSQL store, pgvector
embeddings and a Neo4j graph, then lets you drill from organizations down to people, messages and named entities.

Documentation (open in a browser, no server needed):

- `docs/index.html`: what the POC does, screens, data model, how to run it
- `docs/architecture.html`: architecture read from the code with graphify and codegraph (interactive graph in `docs/architecture/`)
- `docs/developer-manifesto.html`: the rules this repo is built by, and a definition of done
- `docs/why-ontology-pipeline.html`: RAG vs knowledge graph vs ontology pipeline, worked examples on the Enron case

## Layout

| Path | What | Stack |
|---|---|---|
| `services/case-service` | Cases and the case lifecycle (BPMN from C.L.U.E.) | Java 25, Spring Boot 4.0, Flowable 8 |
| `services/pipeline` | Login, ingest, graph, search, ontology APIs | Python 3.13, FastAPI, psycopg 3, neo4j driver, spaCy, Gemini |
| `services/mailparse` | Maildir to JSON lines parser | Rust, `mail-parser` |
| `ui` | The app | React 19, TypeScript, reagraph (WebGL), graphology |
| `db/changelog` | Schemas, tables, roles, demo users | Liquibase 5 |
| `graphdb/constraints.cypher` | Neo4j constraints | Cypher (Community edition) |
| `ontology/ediscovery.yaml` | Classes and relations | YAML |
| `deploy/compose.yml`, `deploy/openshift` | Local containers, OpenShift manifests | Compose, Kustomize |

## Run on a Mac

Needs Docker (or Podman), Python 3.13, Rust, Node 22, JDK 25 and Maven.

```sh
make env        # creates .env; set DATA_DIR (your enron_maildir) and GEMINI_API_KEY
make setup      # venv, Rust parser, UI packages
make infra      # PostgreSQL (pgvector) on 5432, Neo4j on 7474/7687
make migrate    # Liquibase: schemas app, docs, flowable; roles; demo users
make dev        # pipeline-api :8001, case-service :8002, UI http://localhost:5173
```

Already have PostgreSQL 16+ (with pgvector) and Neo4j? Skip `make infra` and point `DB_*` and `NEO4J_*`
in `.env` at them.

Demo users (Liquibase context `dev`): `admin`, `manager`, `counsel`, `reviewer`, password `Passw0rd!`.

Or run everything in containers: `make up`, then open http://localhost:8080.

## End-to-end test

With the stack running: `cd ui && npm run e2e` (set `E2E_BASE` if the UI is not on localhost:5173).
It signs in as manager, counsel and reviewer, creates a case, approves it, ingests 1,500 skilling-j messages,
drills the graph, searches, checks the ontology and walks the workflow to Close case: 20 checks.

## Offline mode (no Java, no Neo4j)

For UI work when Maven or Neo4j is not available: pipeline-api with the graph in memory, and a Python
stand-in for case-service with the same endpoints. Data is lost on restart.

```sh
cd services/pipeline
.venv/bin/uvicorn tests.fakes.serve_offline:app --port 8001 &
.venv/bin/uvicorn tests.fakes.case_service_stub:app --port 8002 &
cd ../../ui && npm run dev
```

## First case

1. Sign in as `manager`, create a case, approve its legal basis.
2. On Overview, pick mailboxes (for example `skilling-j`, `lay-k`) and start an ingest.
3. When the run says Done, open Graph. Double-click to drill down; use the trail on the left to go back.

## OpenShift

```sh
make build-images                       # then push the four images to your registry
oc apply -k deploy/openshift/dev-databases   # optional, dev namespaces only
oc apply -k deploy/openshift
```

Secrets go in `ontology-secrets` (from your vault). The `migrate` Job runs Liquibase.

## Roles

Roles live in `app.roles` and are created by Liquibase (`db/changelog/changes/0005-seed-roles-users.sql`).
To add one, write a new changeset; never edit an applied one.

| Role | Can |
|---|---|
| ADMIN | everything, list and create users |
| CASE_MANAGER | create cases, approve legal basis, ingest, confirm collection, close, archive |
| COUNSEL | sign off review |
| REVIEWER | search and explore |
| VIEWER | read only |
