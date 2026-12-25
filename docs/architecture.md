# Architecture

Last updated: 24 Dec 2026. Decisions referenced by ID are in the [decision register](decision-register.md).

## Principles

1. **Guarantees live in code and database constraints, never in a model.** AI is used only where input is unstructured and output is checkable (D-011).
2. **One real agent.** The internal investigation is the only autonomous step, and it is read-only (D-027).
3. **Split only with a reason you can say in one sentence** (independent scaling, failure isolation, different language, security boundary, different release cycle). The core stays one transaction boundary (D-022).
4. **At-least-once delivery plus idempotency everywhere.** Acknowledge only after work is durably saved.
5. **Prevent with idempotency, detect with reconciliation** (D-028).

## Three boundaries

```mermaid
flowchart TB
  subgraph SIMIN[Simulated customer: inbound]
    MAIL[GreenMail<br/>AP inbox]
    EINV[e-invoice sender]
  end

  subgraph OURS[Our platform]
    ING[ingestion-gateway<br/>Go]
    EXT[extraction-workers<br/>Python]
    subgraph CORE[core: Python modular monolith, no LLM]
      API[core-api]
      WRK[core-workers]
      M1[invoices + dedup]
      M2[validation]
      M3[matching]
      M4[cases state machine]
      M5[payment run]
      M6[notifications]
      M7[outbox relay]
      M8[ERP read model]
    end
    AGT[agent-workers<br/>LangGraph]
    IDX[knowledge-indexer]
    ERPC[erp-connector]
    MCP[erp-mcp · email-mcp · gst-mcp]
    FE[frontend<br/>Next.js]
    MG[[model gateway<br/>library]]
  end

  subgraph INFRA[Infrastructure we run]
    PG[(Postgres + pgvector)]
    K[(Kafka)]
    S3[(Object storage)]
    OTEL[OTel collector + LGTM]
    LLM[LLM API / Ollama]
  end

  subgraph SIMOUT[Simulated customer: systems we call]
    ERP[ERPNext]
    GST[GST portal simulator]
    BANK[Bank simulator]
  end

  MAIL -- IMAP --> ING
  EINV -- HTTP webhook --> ING
  ING -- raw file --> S3
  ING -- submission.received --> K
  K --> EXT
  EXT -- read --> S3
  EXT -. uses .-> MG
  EXT -- extraction.completed --> K
  K --> WRK
  API --- PG
  WRK --- PG
  M7 -- domain events --> K
  WRK -- agent job --> K
  K --> AGT
  AGT -. uses .-> MG
  AGT -- MCP --> MCP
  AGT -- read only --> PG
  AGT -- agent.report --> K
  MCP --> ERP
  MCP --> GST
  MCP -- SMTP --> MAIL
  ERPC -- REST --> ERP
  ERPC -- erp.* events --> K
  M2 -- lookup --> GST
  M5 -- payment file --> BANK
  K --> IDX
  IDX --> PG
  FE -- HTTP --> API
  MG --> LLM
  ING & EXT & CORE & AGT & IDX & ERPC -.-> OTEL
```

## Deployables (D-022)

| # | Deployable | Language | Responsibility | Owns | Reason it is separate |
|---|---|---|---|---|---|
| 1 | ingestion-gateway | Go | IMAP poll of the AP inbox; e-invoice webhook; store raw file; publish `submission.received`. Idempotent on Message-ID + file hash | Object storage writes | Different language; bursty I/O; keeps accepting invoices when the LLM is down |
| 2 | extraction-workers | Python | OCR/LLM extraction, deterministic validators; `extraction.completed` / `extraction.failed`; rate limiter, circuit breaker, DLQ | Nothing permanent | Different resource profile; scales independently; failure isolation (D-023) |
| 3 | core-api | Python | The only API the frontend calls | Postgres, one schema per module | One transaction boundary for the guarantees |
| 4 | core-workers | Python | Same codebase, different entrypoint: event consumers, case timers (missing-GRN wait), outbox relay, payment runs | Same | API and background work scale separately |
| 5 | agent-workers | Python | Investigation agent, vendor-reply parsing, email drafting; retrieval as a tool | Nothing | **Security**: reads untrusted vendor text, so it runs away from anything that can write invoices or payments (D-027) |
| 6 | knowledge-indexer | Python | Chunks and embeds policies, contracts and resolved cases | `knowledge` schema (pgvector) | Batch, compute-heavy work |
| 7 | erp-connector | Python | Incremental ERP sync, on-demand PO/GRN refresh, translation into our model | Sync cursors | Anti-corruption layer: a new customer ERP means a new connector, the core is unchanged (D-025) |
| 8–10 | erp-mcp, email-mcp, gst-mcp | Python | Tools for the agent: read POs/GRNs/history; send **approved** vendor emails; GSTIN lookup | Customer-system credentials | Security boundary, least privilege (D-024) |
| 11 | frontend | TypeScript | Clerk queue, case view, approvals, dashboards | Nothing | Different stack and release cycle |
| — | model gateway | Python library | Every LLM call: routing, fallback, token and cost tracking (D-018) | — | A library, so no extra network hop |

Week 6 adds **notifications** as a separate service, extracted from the core with the strangler pattern.

## Core modules and data ownership

Each module owns one Postgres schema and talks to others only through its public interface. No module reads another module's tables.

| Module | Schema | Key tables (week it lands) | Notes |
|---|---|---|---|
| intake | `intake` | `submission` (W1) | One row per received copy; `source`, `message_id`, `file_sha256`, `object_key` |
| invoices | `invoices` | `invoice`, `invoice_line` (W1) | `UNIQUE (entity_id, supplier_gstin, document_type, invoice_no_norm, fiscal_year)` (D-012); `submission.invoice_id` links copies (D-014) |
| validation | `validation` | `check_result` (W2) | GSTIN checksum offline; portal lookup via simulator adapter |
| erp_read | `erp_read` | `purchase_order`, `po_line`, `grn`, `grn_line`, `sync_cursor` (W2) | Written only by events from erp-connector |
| matching | `matching` | `match_result`, `variance` (W2) | Tolerance rules; price and quantity variance |
| cases | `cases` | `case`, `case_event`, `timer` (W2) | Plain state machine (D-026); `ERP_NOT_VERIFIED` state |
| payments | `payments` | `payment_run`, `payment_instruction` (W4) | `UNIQUE (invoice_id) WHERE status is live`; idempotency key; D-028 states |
| outbox | `outbox` | `event` (W1) | Written in the same transaction as the change; relay publishes and marks sent |
| audit | `audit` | `log` (W2) | Append-only |
| knowledge | `knowledge` | `chunk` with `vector` column (W4) | Owned by knowledge-indexer; agent has read-only role |

Every business table carries `entity_id` from day one (D-010).

## Events (Kafka topics)

Key = `submission_id` until an invoice exists, then `invoice_id`. All payloads carry `event_id`, `occurred_at`, `correlation_id`, `schema_version`; W3C `traceparent` travels in message headers. Consumers are idempotent on `event_id`.

| Topic | Producer | Consumers |
|---|---|---|
| `submission.received` | ingestion-gateway | extraction-workers (PDF), core-workers (e-invoice JSON) |
| `extraction.completed` / `extraction.failed` | extraction-workers | core-workers |
| `erp.po.upserted`, `erp.grn.upserted` | erp-connector | core-workers |
| `erp.refresh.requested` / `erp.refresh.completed` | core (outbox) / erp-connector | erp-connector / core-workers |
| `agent.job.requested` / `agent.report.completed` | core (outbox) / agent-workers | agent-workers / core-workers |
| `case.opened`, `case.resolved` | core (outbox) | knowledge-indexer, notifications (W6) |
| `payment.instruction.*` | core (outbox) | notifications, reconciliation |
| `<topic>.dlq` | the consumer of `<topic>`, after N failed attempts (D-013) | operator dashboard |

## Failure handling

| Failure | Behaviour | Decision / test |
|---|---|---|
| Ingestion crashes mid-download | Email marked processed only after file stored **and** event published; refetch on restart; file key is the hash; duplicate event becomes a linked submission | FT-01 |
| LLM provider down | Circuit breaker opens; PDFs wait in Kafka; e-invoices keep flowing; alert on backlog age vs MSME deadline; recovery at limited rate with jitter, earliest deadline first; near-deadline invoices to manual entry | D-023, FT-02 |
| Concurrent duplicates | Unique constraint refuses the second insert; it becomes a linked submission; message acknowledged | D-012, D-014, FT-03 |
| ERPNext down at refresh | Case opens as `ERP_NOT_VERIFIED`; refresh retried on a timer; no vendor contact until verified | D-025, FT-04 |
| Prompt injection in a vendor reply | Agent has no write access; output is a schema; a case closes only on a matching credit-note document; suspicious text flagged for a person | D-027, FT-05 |
| Bank times out after receiving the file | Instruction set to `OUTCOME_UNKNOWN`; status lookup by our idempotency key; resend only with the same key; alert if unresolved after N minutes; daily reconciliation | D-028, FT-06 |

## Observability

- OpenTelemetry SDK in every service; OTLP to the collector inside `grafana/otel-lgtm` locally.
- One trace per invoice from IMAP fetch (Go) through extraction and core (Python): trace context injected into Kafka headers.
- Metrics: RED per service, consumer lag, **oldest message age** per topic, LLM tokens and ₹ per invoice, touchless rate, duplicates received per channel.
- Logs: JSON, with `trace_id`, `correlation_id`, `entity_id`.

## Deployment path

1. Weeks 1–6: Docker Compose on Aman's machine ([dev-setup.md](dev-setup.md)).
2. Week 7: local Kubernetes (kind or k3d) with one Helm chart per deployable.
3. Week 8: Terraform to a free-tier cloud account with budget alerts; everything torn down with one command.
