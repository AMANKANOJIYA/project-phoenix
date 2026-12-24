# Product backlog

Epics map to sprints in [plan.md](plan.md). Week 1 stories are also GitHub issues (milestone "Sprint 1"). Stories use the format: *As a … I want … so that …*, with acceptance criteria in the issue.

Priority: **P0** MVP-critical · **P1** needed for the portfolio story · **P2** nice to have · **P3** phase 2.

## E1 Intake (Sprint 1)
- P0 E-invoice JSON webhook, idempotent on file hash
- P0 IMAP intake from the AP inbox, ack after durable save
- P0 Submission ≠ invoice data model with linked submissions (D-014)
- P0 Unique invoice key with conservative normalisation (D-012)
- P0 Transactional outbox and relay
- P1 Fuzzy duplicate flagging (aggressive normalisation, never blocks)

## E2 Deterministic core (Sprint 2)
- P0 GSTIN checksum offline + GST simulator lookup with timeout/retry
- P0 Three-way match with tolerance rules; price and quantity variance amounts
- P0 Cases state machine (D-026), including `ERP_NOT_VERIFIED`
- P0 Missing-GRN case waits and resumes when the GRN arrives (timers in core-workers)
- P0 erp-connector: incremental sync + refresh-before-exception (D-025)
- P0 ERPNext seeded by the generator
- P1 IMS action by rule: accept / pending; rejection only by a person
- P1 Audit log of every state change
- P2 Service invoices matched against a completion certificate

## E3 AI extraction and evals (Sprint 3)
- P0 Model gateway: one interface, per-task routing, fallback, token + ₹ tracking (D-018)
- P0 Extraction workers with validators and the silent-error metric
- P0 Generator renders PDFs with injected exceptions and labels
- P0 Coverage eval set (300) and eval harness in CI
- P0 Resilience: rate limiter, backoff with jitter, circuit breaker, DLQ, backlog-age alert (D-023)
- P1 D-020 decided by eval: OCR + text LLM vs vision-language model
- P1 Golden extraction set (~50 DocILE documents)

## E4 Agent, MCP, RAG and UI (Sprint 4)
- P0 erp-mcp, email-mcp, gst-mcp with least-privilege credentials
- P0 Investigation agent in LangGraph: step and cost limits, validated report schema (D-027)
- P0 Vendor-email drafting; clerk approves before email-mcp sends
- P0 Vendor-reply parsing into a structured outcome
- P0 Knowledge indexer + retrieval tool over policies, contracts, resolved cases (pgvector)
- P0 Frontend: clerk queue, case view with evidence, approve/reject
- P0 Payment run + bank simulator; D-028 state machine; maker-checker release
- P1 Credit note closes a case by rule when amounts match
- P1 MVP metrics report generated from the eval run

## E5 Hardening (Sprint 5)
- P0 FT-01…06 automated in CI ([fault-injection.md](fault-injection.md))
- P0 Realism eval set (~500) calibrated from BPI 2019
- P1 Prompt-injection eval set for the agent
- P1 SLOs and Grafana dashboards (touchless rate, cycle time, backlog age, ₹/invoice)
- P1 Multi-entity demo (two plants, two GSTINs)
- P1 Daily bank reconciliation job with alerts

## E6 Evolve and scale (Sprint 6)
- P1 Extract notifications into its own service with the strangler pattern
- P1 Consumer-driven contract tests for every event
- P1 Load test: month-end burst; record throughput and ₹/invoice
- P2 Shared rate-limit counter across extraction workers (first real reason for Redis)

## E7 Kubernetes (Sprint 7)
- P1 kind/k3d cluster; Helm chart per deployable; probes; config and secrets
- P2 HPA on extraction-workers driven by consumer lag

## E8 Cloud and story (Sprint 8)
- P1 Terraform for a free-tier account; budget alerts; one-command teardown
- P1 Multi-arch images in CI
- P1 Demo video, final README, interview walkthrough, resume bullets

## Phase 2 (not in the 8 weeks)
- P3 Vendor portal with external authentication
- P3 Scanned paper invoices
- P3 TDS calculation
- P3 Vendor bank-detail-change fraud controls (call-back verification workflow)
- P3 Vendor due diligence: public financials + OpenSanctions screening (D-008)
