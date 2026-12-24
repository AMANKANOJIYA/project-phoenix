# Project Phoenix

AI-native accounts payable (AP) exception handling for a large Indian manufacturer.

Phoenix takes in supplier invoices (email PDFs and GST e-invoice JSON), extracts and validates them, matches them against purchase orders and goods receipts, and turns every mismatch into a case. A bounded, read-only AI agent investigates each case and drafts the vendor email; people approve anything that speaks to a vendor, has tax effect or moves money. Every guarantee (no duplicate invoice, no double payment) lives in deterministic code and database constraints, never in a model.

> Status: **Sprint 0 done (24 Dec 2026).** Plan locked, docs written, local infrastructure defined. Week 1 starts Mon 28 Dec 2026.

## Why this project exists

A portfolio project built to production standards, aimed at SDE / Forward Deployed Engineer roles with AI. It is designed to answer the interview questions those roles ask: how do you make an AI system safe around money, what happens when each dependency fails, and how would you integrate it with a customer's ERP.

## The modelled customer

- Indian manufacturer, 1,000+ employees, several plants and GSTINs, a shared-services AP team.
- Material invoices are three-way matched (PO, GRN, invoice); service invoices are matched against a completion certificate.
- GST, IMS, TDS and MSME payment rules apply.
- Their ERP is played by **ERPNext**; their bank and the GST portal are simulators we build.

## Architecture at a glance

```
 Supplier email (IMAP) ─┐                 ┌─> extraction-workers (Python, OCR + LLM, validators)
 e-invoice JSON (HTTP) ─┴─> ingestion-gateway (Go) ──event──┤
                              │ raw file                    └─> core (e-invoice JSON skips extraction)
                              v
                        object storage            core (Python modular monolith, no LLM)
                                                   invoices + dedup | validation | matching | cases
                                                   payment run | notifications | outbox | ERP read model
                                                        │ jobs               │ adapters
                                                        v                    v
                                   agent-workers (LangGraph)          erp-connector ── ERPNext
                                     │ MCP (read-only tools)          gst / bank simulators
                                     v
                         erp-mcp · email-mcp · gst-mcp      knowledge-indexer ─> pgvector
 frontend (Next.js) ──> core-api only
```

Full detail: [docs/architecture.md](docs/architecture.md). The original whiteboard ("Project Phoenix architecture v1") is in Aman's Claude account.

## Repository map

| Path | What lives there | Language |
|---|---|---|
| `services/ingestion-gateway` | Email + webhook intake, raw file to object storage, `submission.received` event | Go |
| `services/core` | `core-api` and `core-workers` (same codebase, two entrypoints) | Python |
| `services/extraction-workers` | PDF extraction with validators, rate limiter, circuit breaker, DLQ | Python |
| `services/agent-workers` | Investigation agent, reply parsing, drafting (LangGraph), retrieval tool | Python |
| `services/knowledge-indexer` | Chunks and embeds policies, contracts and resolved cases | Python |
| `services/erp-connector` | ERP sync + on-demand refresh, anti-corruption layer | Python |
| `mcp/*` | MCP servers the agent uses: ERP, email, GST | Python |
| `simulators/*` | GST portal and bank stand-ins, with fault injection | Python |
| `tools/generator` | Labelled data generator: vendors, POs, GRNs, invoices, injected exceptions | Python |
| `frontend` | Clerk queue, case view, approvals, dashboards (scaffolded in week 4) | TypeScript |
| `deploy/compose` | Local environment (Docker Compose profiles) | YAML |
| `deploy/helm`, `deploy/terraform` | Weeks 7–8 | |
| `docs/` | PRD, architecture, ADRs, decision register, plan, backlog, ways of working | |

## Quick start

Prerequisites: Docker (Desktop or Engine with Compose v2), Go 1.27+, Python 3.13 with [uv](https://docs.astral.sh/uv/), Node 22 (from week 4), `make`.

```bash
git clone git@github.com:AMANKANOJIYA/project-phoenix.git
cd project-phoenix
make setup        # copies .env.example to .env, installs Python and Go deps
make up           # infrastructure: Postgres+pgvector, Kafka, object storage, mail server, Grafana LGTM
make topics       # creates the Kafka topics
make run-core     # core-api on http://localhost:8000/healthz
make run-ingestion  # ingestion-gateway on http://localhost:8081/healthz
make test
make down
```

Memory budget and the heavier profiles (ERPNext, local LLM) are in [docs/dev-setup.md](docs/dev-setup.md).

## Documents

- [Product requirements and scope](docs/PRD.md)
- [Architecture](docs/architecture.md)
- [Decision register](docs/decision-register.md) and [ADRs](docs/adr/)
- [8-week plan and week 1 tasks](docs/plan.md)
- [Backlog](docs/backlog.md)
- [Ways of working (Agile)](docs/agile.md)
- [Fault-injection tests](docs/fault-injection.md)
- [Research still owed](docs/research-todo.md)
- [Local environment](docs/dev-setup.md)

## Build rules

This project is built with Claude Code, under ownership tiers (D-004). The guarantees are hand-written by Aman; see [CLAUDE.md](CLAUDE.md) for what an assistant may and may not write.
