# Decision register

Every architecture and scope decision, with its status. Decisions D-001 to D-028 were made in the discovery sessions of 21 Dec 2026. Entries marked **Default (24 Dec)** were open at the end of discovery; a sensible default was picked on 24 Dec so the build can start, and Aman can overturn any of them in week 1 by editing this file and the matching ADR.

Status values: **Agreed** (Aman said yes), **Decided** (Aman delegated the call), **Default (24 Dec)** (picked to unblock, awaiting Aman's yes or no), **Open** (decided later, on evidence).

## Product and scope

| ID | Topic | Decision | Status |
|---|---|---|---|
| D-001 | Target profile | SDE/backend with AI and FDE with AI, at AI-product companies | Agreed |
| D-002 | Capacity | 8 weeks × 20+ hours, built with Claude Code | Agreed |
| D-003 | Required capabilities | LangGraph, MCP, RAG, evals, OpenTelemetry, fault injection, Next.js, lightweight Agile process; each must have a real job in the workflow | Agreed |
| D-004 | Build method | Ownership tiers (core / assisted / scaffold) plus a no-notes explanation gate per component. See [agile.md](agile.md) and [CLAUDE.md](../CLAUDE.md) | Agreed |
| D-005 | Kubernetes, Helm, Terraform | Weeks 7–8; first to slip | Agreed |
| D-006 | Domain | Finance ops: AP exception handling | Agreed |
| D-007 | Data strategy | DocILE and FATURA for documents, BPI Challenge 2019 to calibrate the simulator, ERPNext as the customer system, a labelled exception generator as the main ground truth | Agreed |
| D-008 | Indian listed-company reports analyser | Not the main project; vendor due diligence (financials + sanctions screening) goes to the phase-2 backlog | Agreed |
| D-009 | Customer profile | Indian manufacturer, 1,000+ employees, several plants and GSTINs, shared-services AP team. Material invoices three-way matched; service invoices matched to a completion certificate. GST, IMS, TDS and MSME rules apply | Agreed (volume and approval thresholds still to research) |
| D-010 | Multi-entity | Multi-entity data model from day one; single-entity demo until week 5 | Default (24 Dec), was Proposed |
| D-015 | MVP scope (end of week 4) | Channels: email PDF + e-invoice JSON. Exceptions: price variance, quantity variance, duplicate, missing GRN (wait and resume). GSTIN check as validation only. Out of scope: see [PRD.md](PRD.md) | Agreed |
| D-016 | MVP success criteria | Targets in [PRD.md](PRD.md#success-measures), measured on labelled eval sets | Agreed |
| D-017 | Budget | ₹0 development cash; ₹5–10 per invoice product target. Cloud card on file with alerts; all infrastructure created and torn down by Terraform | Agreed |

## Correctness and data

| ID | Topic | Decision | Status |
|---|---|---|---|
| D-011 | Where autonomy is allowed | Deterministic: ingestion, validation, duplicate guarantee, matching, IMS accept/pending, scheduling. AI-assisted with validators: extraction, explanations, vendor-reply parsing, drafting. Bounded read-only agent: internal investigation. Human: IMS rejection, disputed outcomes, payment release, vendor emails until a send policy exists | Agreed |
| D-012 | Duplicate guarantee | Layer 1: DB unique constraint on (supplier GSTIN, conservatively normalised invoice number, financial year); separators between digit groups kept; date excluded from the key. Layer 2: one live payment instruction per invoice + idempotency key to the bank. Layer 3: aggressive normalisation in a fuzzy layer that flags for a person and never blocks | Agreed |
| D-014 | Data model | Submission ≠ invoice. Many submissions → one invoice. A duplicate becomes a linked submission; a key match with different content is held for a person | Agreed |
| D-025 | ERP data access | Incremental sync of POs/GRNs into a read model in Postgres, plus an on-demand refresh of that PO and its GRNs before any exception is raised. If the ERP is down: open the case as "ERP not verified", retry, never contact the vendor until verified | Default (24 Dec), was Proposed; the 10:05 walkthrough is week 2's explanation gate |
| D-028 | Payment state machine | `CREATED → SUBMITTED → ACCEPTED → SETTLED`, `REJECTED`, explicit `OUTCOME_UNKNOWN`; status lookup by our idempotency key; resend only with the same key; one live instruction per invoice; daily bank reconciliation; alert on stuck UNKNOWN | Agreed |

## Architecture

| ID | Topic | Decision | Status |
|---|---|---|---|
| D-013 | Message broker | **Apache Kafka** (KRaft, single node locally). Reasons: replay after a bug fix, per-invoice ordering by key, fan-out through consumer groups, DLQ topics, and it is on the learning list (say so in interviews). Transactional outbox stays mandatory. Postgres queue is the documented fallback. See [ADR-0005](adr/0005-kafka-as-broker.md) | Default (24 Dec), was Open |
| D-018 | Model strategy | Hybrid: free-tier API models for quality-critical work (extraction evals, agent), a local ~7–8B model (Ollama) for dev loops and fallback, local embeddings, all behind one in-process model gateway with per-task routing, fallback chain and cost tracking. Specific API provider chosen in week 3 by eval | Default (24 Dec), was Proposed |
| D-019 | Dev environment | Everything containerised; Compose profiles so the base stack fits a 16 GB machine; multi-arch images; local first, cloud later. Mac with 24 GB+ recommended but not required to start | Default (24 Dec), was Proposed |
| D-020 | Extraction approach | OCR + text LLM vs vision-language model | Open, decided by eval in week 3 |
| D-021 | Language | Go for ingestion-gateway; Python for everything else. Reasons: real Go evidence; trace context propagated across two languages | Decided |
| D-022 | Deployment layout | Deterministic core (no LLM) as a modular monolith running as core-api + core-workers, plus ingestion-gateway, extraction-workers, agent-workers, knowledge-indexer, erp-connector, 3 MCP servers, frontend. Notifications extracted as a service in week 6 (strangler exercise) | Agreed |
| D-023 | Resilience around the LLM | Durable queue; raw files in object storage; rate-limited extraction workers; backoff with jitter; circuit breaker; deadline-aware ordering (MSME due date first); DLQ; alert on backlog age; near-deadline invoices go to manual entry | Agreed (part of the walkthrough) |
| D-024 | Where MCP is used | MCP only for tools the model uses (the agent). Deterministic services use direct adapters (IMAP, REST, files) | Agreed |
| D-026 | Case workflow engine | Plain state machine in the core; LangGraph only inside agent-workers | Agreed |
| D-027 | Agent isolation | No write access to core data; case context arrives in the job; read-only knowledge access; tools only via MCP; output is a validated schema, not free text | Agreed |
| D-029 | Repository | One private monorepo `AMANKANOJIYA/project-phoenix`; uv workspace for Python, one Go module, Next.js app in `frontend/` | Default (24 Dec) |
| D-030 | Local infrastructure | PostgreSQL 17 + pgvector (also the vector store); Kafka 4.3 KRaft; SeaweedFS for S3-compatible object storage (MinIO no longer publishes community images); GreenMail as the test IMAP/SMTP server; Grafana `otel-lgtm` for collector + metrics + traces + logs; Ollama for the local model; ERPNext via `frappe_docker` in its own profile. No Redis until something justifies it | Default (24 Dec) |
| D-031 | Edge proxy | Traefik from week 4 (Docker labels locally, Ingress in Kubernetes later) | Default (24 Dec) |
| D-032 | Python stack | Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2 core + psycopg 3, Alembic, confluent-kafka, OpenTelemetry SDK, pytest, ruff | Default (24 Dec) |

## Non-functional

| ID | Topic | Decision | Status |
|---|---|---|---|
| NFR-01 | Scalability | Scaling dimensions: invoice volume, number of entities/GSTINs, concurrent clerks. Volume figure still owed (see [research-todo.md](research-todo.md)) | Partly resolved |
| FT-01…06 | Fault-injection tests | Six failure scenarios, automated; see [fault-injection.md](fault-injection.md) | Logged |
