# Product requirements: Phoenix AP exception handling

Owner: Aman Kanojiya · Last updated: 24 Dec 2026 · Status: scope locked for the MVP (D-015, D-016)

## 1. Problem

A shared-services AP team at a 1,000+ employee Indian manufacturer receives supplier invoices by email, e-invoice and paper. Most invoices are clean; a minority do not match the purchase order (PO) or goods receipt note (GRN). Today clerks find those mismatches by hand, chase procurement, stores and the vendor by email, and risk three expensive failures:

1. **Paying twice** (the same invoice via two channels, or a resubmission).
2. **Overpaying** (price above PO, billing for goods never received).
3. **Paying late** to MSME vendors (statutory deadline and interest) or losing GST input credit through the wrong IMS action.

## 2. Users

| Role | Needs |
|---|---|
| AP clerk | A queue of cases with the evidence already gathered, a drafted vendor email, one-click approve |
| AP approver / manager | Maker-checker release of payment runs; exception and cycle-time dashboards |
| Procurement buyer, stores | Answer the agent's internal questions (was a price change agreed? are 950 units final?) |
| Vendor (external) | Receives clear, accurate emails; no vendor portal in the MVP |

## 3. The core workflow (one invoice, end to end)

Example: PO for 1,000 units at ₹380; GRN shows 950 received; invoice bills 1,000 units at ₹400 + 18% GST = ₹4,72,000.

1. Ingestion fetches the email over IMAP (idempotency key: Message-ID + file hash), stores the raw PDF, publishes `submission.received`.
2. Extraction workers run OCR + LLM through the model gateway, then deterministic validators (line totals + GST = total, GSTIN checksum, PO format). The invoice is internally consistent.
3. Core inserts the invoice under the unique key (D-012). New invoice, no duplicate.
4. Validation checks the GSTIN against the GST simulator (deterministic adapter, not MCP).
5. Matching against the ERP read model finds **two exceptions**: price variance ₹23,600 and quantity variance ₹22,420.
6. erp-connector refreshes that PO and its GRNs (D-025): no amendment, still 950 received, so the exception is real.
7. A case opens. IMS action set to **pending**. MSME timer runs from acceptance.
8. agent-workers investigate: read PO history and GRN through erp-mcp, retrieve contract terms, return a **report**. The agent writes nothing.
9. The clerk sees case + report. The agent drafts the vendor email; **the clerk approves it**; email-mcp sends it.
10. The vendor's reply comes back through steps 1–2; the agent parses it as "will issue a credit note for ₹46,020".
11. The credit note arrives as a new submission linked to the invoice; the amount matches the variance exactly, so **a rule closes the case**.
12. Payment run sends one instruction for **₹4,25,980** with an idempotency key; **a person releases it**; IMS action changes to accept.
13. `case.resolved` → the knowledge indexer embeds the resolution for future investigations.

## 4. MVP scope (end of week 4, D-015)

**In:**
- Channels: email PDF, GST e-invoice JSON (JSON skips extraction).
- Exceptions handled end to end: price variance, quantity variance, duplicate, missing GRN (case waits and resumes when the GRN arrives).
- GSTIN check as a validation step only.
- Investigation agent (read-only), vendor-email drafting with human approval, reply parsing.
- Payment-run file to the bank simulator; IMS accept/pending by rule.
- Clerk UI: queue, case view, approval.

**Out (deliberately):**
- Vendor portal (phase 2), scanned paper (later; DocILE has scans)
- Multiple entities in the UI (model supports them, D-010)
- TDS calculation
- Real IMS / GST portal integration (simulated)
- Vendor bank-detail-change fraud checks
- Real payment gateway or real money
- Kubernetes and Terraform (weeks 7–8, D-005)
- Vendor due diligence (D-008, phase 2)

## 5. Guarantees (non-negotiable)

| Guarantee | Mechanism | Where |
|---|---|---|
| An invoice is recorded once | Unique constraint (supplier GSTIN, document type, normalised number, FY) | Postgres, core |
| An invoice is paid at most once | One live payment instruction per invoice + bank idempotency key + daily reconciliation | core payment-run |
| No event is lost between DB write and broker | Transactional outbox + relay | core |
| Nothing leaves the company on unverified data | "ERP not verified" state blocks vendor contact | core cases |
| The agent cannot change money or records | No write access; validated output schema; tools via MCP only | agent-workers |
| Tax actions are rule-driven | IMS accept/pending by case state; rejection only by a person | core |

## 6. Success measures

Measured on labelled evaluation sets produced by the generator (D-007), since there is no real customer.

| Metric | Target | Why |
|---|---|---|
| Extraction accuracy, key fields (GSTIN, invoice no., date, total, GST) | ≥ 95% exact on PDFs; 100% on e-invoice JSON; **0 silent errors** on amount and identity fields | Validators catch the rest; a wrong value must never pass unnoticed |
| Exception recall | Exact duplicates 100% (incl. concurrency test); variances ≥ 98% | A missed duplicate is a double payment |
| Exception precision | ≥ 90% | Protects clerks' time |
| Touchless rate | ≥ 75% of clean invoices | Starting target; raise after first eval |
| Cycle time | p95 < 2 min system processing for a clean invoice | Case resolution time is measured but not targeted |
| Cost per invoice | ₹5–10 product target; ₹0 actual dev spend | D-017 |
| Duplicate payments | 0, including under FT-01…06 | |

Eval sets: **coverage set** 300 (50 per exception type × 4 + 100 clean); **realism set** ~500 with exception ratio calibrated from BPI 2019; **golden extraction set** ~50 hand-checked DocILE documents.

## 7. Non-functional requirements

- **NFR-01 Scalability:** invoice volume, number of entities/GSTINs, concurrent clerks. Each core module has hard boundaries so it can become a service when metrics show a need.
- **NFR-02 Volume:** about 1,000 invoices/month (assumption, source still owed); design for 10×.
- **Resilience:** an LLM outage degrades, never stops, the system (D-023). Every external call has a timeout, retry with jitter and a circuit breaker.
- **Observability:** one trace per invoice across Go and Python (W3C trace context in Kafka headers); correlation id = submission id; RED metrics per service; backlog-age alert.
- **Security:** least-privilege credentials per MCP server; untrusted vendor text handled as data; audit log of every state change.
- **Cost:** token and infra cost recorded per invoice by the model gateway.

## 8. Open questions

See [research-todo.md](research-todo.md) (a source for the monthly volume, real approval thresholds, sources for the D-034 deadlines) and D-020 in the [decision register](decision-register.md).
