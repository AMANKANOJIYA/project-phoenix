# 8-week plan

Capacity: 20+ hours a week (D-002), alongside DSA / LLD / HLD prep. Sprints are one week, Monday to Sunday. Dates assume week 1 starts Mon 28 Dec 2026; if it slips, shift every row by the same amount.

| Sprint | Dates | Goal (the one sentence the demo must prove) | Explanation gate (no notes, out loud) |
|---|---|---|---|
| 0 | 24 Dec | Plan locked; repo, docs and local infrastructure ready | Walk one invoice through the architecture |
| 1 | 28 Dec – 3 Jan | **Walking skeleton:** an e-invoice JSON and an emailed PDF enter, are stored once, and show up in Postgres with one trace across Go and Python | Why the unique key has no date in it; what the outbox prevents |
| 2 | 4 – 10 Jan | **Deterministic core:** validation, three-way matching, cases state machine, missing-GRN wait and resume, ERPNext sync + refresh | D-025 at 10:05 (GRN posted 10:01, sync every 15 min) |
| 3 | 11 – 17 Jan | **AI extraction with evals:** extraction-workers, model gateway, PDF generator, coverage eval set, D-020 decided by numbers, resilience (D-023) | Thundering herd and the circuit breaker |
| 4 | 18 – 24 Jan | **MVP:** agent investigation via MCP, RAG over policies, clerk UI with approvals, payment run to the bank simulator; MVP metrics report | Why there is exactly one agent |
| 5 | 25 – 31 Jan | **Hardening:** FT-01…06 automated, realism eval set, prompt-injection evals, dashboards and SLOs, multi-entity demo | Scenario 6 (bank timeout) end to end |
| 6 | 1 – 7 Feb | **Scale and evolve:** extract notifications service (strangler), contract tests, load test, measured ₹ per invoice | Why only notifications was extracted |
| 7 | 8 – 14 Feb | **Kubernetes:** kind/k3d cluster, Helm chart per deployable, probes, HPA on extraction-workers | What changes between Compose and Kubernetes |
| 8 | 15 – 21 Feb | **Cloud + story:** Terraform to free tier with budget alerts and one-command teardown; README, demo video, resume bullets, interview walkthrough | The whole project in 5 minutes |

**What slips first** (D-005): weeks 7–8 infrastructure, then the notifications extraction. The MVP (week 4) and the fault tests (week 5) do not slip.

**MVP done means** (end of week 4): a generated email PDF with the price + quantity variance from the PRD goes in, and a ₹4,25,980 payment instruction comes out after a human approves the vendor email and releases the run, with the trace visible in Grafana and the coverage eval report committed.

---

## Week 1 in detail (28 Dec – 3 Jan)

Tier: **C** = core, hand-written by Aman · **A** = assisted, Aman writes with Claude Code reviewing · **S** = scaffold, Claude Code may write ([agile.md](agile.md)).

| # | Task | Tier | Est. | Done when |
|---|---|---|---|---|
| W1-01 | Run the local stack: `make setup up topics`, confirm every container healthy, note RAM use in `docs/dev-setup.md` | S | 1h | All infra healthy on your machine; memory figure recorded |
| W1-02 | Confirm or overturn the 24 Dec defaults (D-010, D-013, D-018, D-019, D-025, D-029…D-032); edit the register | — | 1h | No entry left at "Default" |
| W1-03 | Core schema migration with Alembic: `intake.submission`, `invoices.invoice`, `invoices.invoice_line`, `outbox.event`, all with `entity_id` | C | 3h | `make migrate` creates them; D-012 unique constraint present |
| W1-04 | Invoice-number normaliser (conservative hard key + aggressive fuzzy key) with table-driven tests from the discovery examples (`INV-001/24-25`, `AMC-1-23` vs `AMC-12-3`) | C | 2h | Tests pass; collision case documented |
| W1-05 | Insert-or-link: concurrent insert of the same invoice → one invoice, two linked submissions; content mismatch → held | C | 3h | Concurrency test (two connections, same key) passes: FT-03 v0 |
| W1-06 | Transactional outbox + relay in core-workers (write in the same transaction; relay publishes and marks sent; idempotent consumer table) | C | 3h | Kill the relay mid-publish, restart, no lost or doubled event |
| W1-07 | ingestion-gateway: e-invoice webhook → store raw JSON in object storage (key = sha256) → publish `submission.received` | A | 2h | Same payload posted twice = one object, two events with same hash |
| W1-08 | ingestion-gateway: IMAP poller for GreenMail; ack only after store + publish | A | 3h | Restart mid-poll reprocesses safely (FT-01 v0) |
| W1-09 | core-workers consumer: e-invoice JSON → parse (deterministic) → insert-or-link | A | 2h | Posting the generator's sample JSON creates one invoice row |
| W1-10 | Trace propagation Go → Kafka headers → Python; one trace visible in Grafana | A | 2h | Screenshot of one trace spanning both services in `docs/` |
| W1-11 | Generator v0: vendors, POs, GRNs and e-invoice JSON, with a ground-truth label per case (clean, duplicate) | S | 2h | `make seed` produces 20 labelled cases |
| W1-12 | Sprint review + retro notes in `docs/sprints/sprint-1.md`; explanation gate recorded | — | 1h | Notes committed; gate passed or retried |

Total ≈ 25h. If the week runs short, cut W1-08 (IMAP) to week 2 before anything else; W1-03 to W1-06 are the point of the week.

**Before you start W1-03**, research item 5 in [research-todo.md](research-todo.md) (credit-note number series) takes 30 minutes and may add a document-type column to the unique key.
