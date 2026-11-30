# Graph Report - ontology-pipeline  (2026-11-29)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 820 nodes · 1969 edges · 39 communities (27 shown, 12 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 106 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Graph API and Neo4j repository
- Pipeline settings, LLM and parser glue
- App lifecycle, DB pool and test fixtures
- Ingest run orchestration
- UI graph explorer (reagraph)
- Auth: users, roles, JWT
- UI workflow and case lifecycle
- UI search and inspector
- Case-service security (JWT, CORS)
- UI shell, routing and login
- Rust mail parser
- Case-service Flowable workflow
- Hybrid search service
- Case-service test stub
- Case-service API errors
- UI cases list and new case
- Case-service repository and state
- Ontology service
- Case-service task and workflow views
- Case-service REST controller
- eDiscovery ontology YAML
- UI HTTP client and auth context
- UI ontology view
- Schema: cases and documents
- UI ingest progress
- Case-service task catalog
- Case-service case records
- Pipeline integration tests
- UI end-to-end flow
- Liquibase master changelog
- Case-service bootstrap
- Schema: users and roles
- doctor.sh tool checks
- Flowable process variables
- dev.sh launcher

## God Nodes (most connected - your core abstractions)
1. `GraphRepository` - 31 edges
2. `get_settings()` - 31 edges
3. `NodeType` - 25 edges
4. `GraphPayload` - 23 edges
5. `MemoryGraphRepository` - 23 edges
6. `WorkflowService` - 22 edges
7. `CaseRepository` - 21 edges
8. `get()` - 20 edges
9. `Neo4jGraphRepository` - 19 edges
10. `run()` - 19 edges

## Surprising Connections (you probably didn't know these)
- `create_app()` --uses--> `AppError`  [INFERRED]
  services/pipeline/src/main.py → services/pipeline/src/exceptions.py
- `get_graph()` --uses--> `GraphRepository`  [INFERRED]
  services/pipeline/src/graph/dependencies.py → services/pipeline/src/graph/repository.py
- `run()` --uses--> `GraphRepository`  [INFERRED]
  services/pipeline/src/ingest/service.py → services/pipeline/src/graph/repository.py
- `ontology()` --uses--> `GraphRepository`  [INFERRED]
  services/pipeline/src/ontology/service.py → services/pipeline/src/graph/repository.py
- `start()` --uses--> `Principal`  [INFERRED]
  services/pipeline/src/ingest/router.py → services/pipeline/src/auth/schemas.py

## Import Cycles
- None detected.

## Communities (39 total, 12 thin omitted)

### Community 0 - "Graph API and Neo4j repository"
Cohesion: 0.05
Nodes (35): AppError, NotFound, NodeType, _edge(), GraphRepository, Neo4jGraphRepository, _node(), expand() (+27 more)

### Community 1 - "Pipeline settings, LLM and parser glue"
Cohesion: 0.05
Nodes (23): current_principal(), decode_token(), issue_token(), system_token(), get_settings(), Settings, signal(), clean_body() (+15 more)

### Community 2 - "App lifecycle, DB pool and test fixtures"
Cohesion: 0.07
Nodes (17): close_pool(), _configure(), get_db(), open_pool(), app_error_handler(), get_graph(), apply_constraints(), close_driver() (+9 more)

### Community 3 - "Ingest run orchestration"
Cohesion: 0.09
Nodes (26): pool(), Conflict, entity_id(), case_exists(), create_run(), fetch(), insert_chunks(), insert_entities() (+18 more)

### Community 4 - "UI graph explorer (reagraph)"
Cohesion: 0.09
Nodes (26): DrillTrail(), GraphCanvas(), GraphErrorBoundary, theme, GraphExplorer(), Toolbar(), ColorMode, COMMUNITY (+18 more)

### Community 5 - "Auth: users, roles, JWT"
Cohesion: 0.12
Nodes (23): require(), check(), InvalidCredentials, create_user(), login(), me(), roles(), users() (+15 more)

### Community 6 - "UI workflow and case lifecycle"
Cohesion: 0.14
Nodes (16): IngestPanel(), describe(), History(), GATES, Lifecycle(), STATES, TaskItem(), TaskList() (+8 more)

### Community 7 - "UI search and inspector"
Cohesion: 0.14
Nodes (19): Spinner(), useCase(), fact(), FACTS, Inspector(), MODES, SearchView(), searchApi (+11 more)

### Community 9 - "UI shell, routing and login"
Cohesion: 0.15
Nodes (9): App(), CaseGraphPage, queryClient, AppShell(), Field(), useAuth(), LoginForm(), CaseSearchPage() (+1 more)

### Community 10 - "Rust mail parser"
Cohesion: 0.11
Nodes (8): Args, clean_name(), main(), parse(), parties(), Party, Record, x_header()

### Community 12 - "Hybrid search service"
Cohesion: 0.17
Nodes (10): Role, search(), EntityHit, Facet, Hit, Mode, SearchResult, _fuse() (+2 more)

### Community 13 - "Case-service test stub"
Cohesion: 0.26
Nodes (15): _case(), complete(), create(), _db(), Decision, event(), Event, _event() (+7 more)

### Community 15 - "UI cases list and new case"
Cohesion: 0.22
Nodes (11): Dialog(), NewCaseDialog(), LABEL, StatusChip(), useCases(), useCreateCase(), casesApi, Case (+3 more)

### Community 16 - "Case-service repository and state"
Cohesion: 0.18
Nodes (3): CaseRepository, CaseEvent, CaseState

### Community 17 - "Ontology service"
Cohesion: 0.18
Nodes (6): ontology(), Ontology, OntologyClass, OntologyRelation, _declared(), ontology()

### Community 18 - "Case-service task and workflow views"
Cohesion: 0.22
Nodes (3): Caller, TaskView, WorkflowView

### Community 19 - "Case-service REST controller"
Cohesion: 0.19
Nodes (4): CaseController, Decision, Event, NewCase

### Community 20 - "eDiscovery ontology YAML"
Cohesion: 0.12
Nodes (15): classes, color, description, id, key, kinds, label, level (+7 more)

### Community 21 - "UI HTTP client and auth context"
Cohesion: 0.24
Nodes (13): AuthContext, AuthProvider(), AuthValue, http(), HttpError, json(), onUnauthorized(), Query (+5 more)

### Community 22 - "UI ontology view"
Cohesion: 0.21
Nodes (10): BEND, Edge(), OntologyView(), POS, radius(), ontologyApi, Ontology, OntologyClass (+2 more)

### Community 23 - "Schema: cases and documents"
Cohesion: 0.24
Nodes (13): app.case_events, app.cases, case_events_case_idx, chunks_embedding_idx, docs.chunks, docs.entities, docs.ingest_runs, docs.message_entities (+5 more)

### Community 24 - "UI ingest progress"
Cohesion: 0.29
Nodes (6): eta(), RunRow(), STAGES, ingestApi, IngestRun, Mailbox

### Community 25 - "Case-service task catalog"
Cohesion: 0.27
Nodes (3): TaskCatalog, Outcome, TaskSpec

### Community 28 - "UI end-to-end flow"
Cohesion: 0.20
Nodes (4): caseUrl, failed, results, sender

### Community 29 - "Liquibase master changelog"
Cohesion: 0.40
Nodes (4): databaseChangeLog, include, file, relativeToChangelogFile

### Community 32 - "Schema: users and roles"
Cohesion: 0.83
Nodes (3): app.roles, app.user_roles, app.users

### Community 33 - "doctor.sh tool checks"
Cohesion: 0.83
Nodes (3): miss(), ok(), doctor.sh script

## Knowledge Gaps
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `get_settings()` connect `Pipeline settings, LLM and parser glue` to `App lifecycle, DB pool and test fixtures`, `Ingest run orchestration`, `Auth: users, roles, JWT`, `Hybrid search service`, `Case-service test stub`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `GraphRepository` (e.g. with `get_graph()` and `NodeType`) actually correct?**
  _`GraphRepository` has 15 INFERRED edges - model-reasoned connections that need verification._
- **Should `Graph API and Neo4j repository` be split into smaller, more focused modules?**
  _Cohesion score 0.05177993527508091 - nodes in this community are weakly interconnected._
- **Why does `GraphRepository` connect `Graph API and Neo4j repository` to `Ontology service`, `App lifecycle, DB pool and test fixtures`, `Ingest run orchestration`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `NodeType` (e.g. with `GraphRepository` and `Neo4jGraphRepository`) actually correct?**
  _`NodeType` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `Pipeline settings, LLM and parser glue` be split into smaller, more focused modules?**
  _Cohesion score 0.052464947987336044 - nodes in this community are weakly interconnected._
- **Why does `MemoryGraphRepository` connect `Graph API and Neo4j repository` to `App lifecycle, DB pool and test fixtures`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._