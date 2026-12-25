# Research still owed

Open questions from discovery. Each answer needs a source link and goes into the PRD or the decision register. None of these were checked on 24 Dec; they are your homework, not facts.

Update 25 Dec: #1, #3, #4 and #5 are answered below, but **no source has been recorded for any of them yet**. Add a link for each before quoting it as fact.

| # | Question | Why it matters | Feeds | Status |
|---|---|---|---|---|
| 1 | Monthly invoice volume for a 1,000+ employee Indian manufacturer (with a source) | Sizes NFR-01, the realism eval set and the cost target | NFR-01, D-016 | **Answered 25 Dec, source missing** (NFR-02) |
| 2 | Approval roles and rupee thresholds; what happens when an approver is away | Payment-run maker-checker rules | E4 payment run | **Open:** needs real DoA examples. D-035 holds assumed defaults until then; approver absence is not covered yet |
| 3 | How the MSMED Act defines the "day of acceptance" when the buyer raises a written objection | Whether raising a dispute in writing quickly is a legal requirement for the case workflow | Cases timers | **Answered 25 Dec, source missing** (D-034) |
| 4 | How long an invoice can stay pending in IMS | Timer on the pending state | IMS rule | **Answered 25 Dec, source missing** (D-034) |
| 5 | Do suppliers' credit notes use a separate number series from invoices? | If yes, the unique key needs a document-type column (do this before W1-03) | D-012 | **Answered 25 Dec, source missing** (D-012) |
| 6 | Licences of DocILE and FATURA: can samples be committed to a private repo / shown in a public demo? | Data in the repo | D-007 | Open |
| 7 | Which free-tier LLM APIs allow this use and what their rate limits are today | Model gateway routing, D-018 | W3 | Open |
| 8 | Whether ERPNext's images run on arm64 (if you move to a Mac) | D-019 | W2 | Open |

## Findings (25 Dec)

### 1. Monthly invoice volume
About 1,000 invoices/month; design for 10× (NFR-02).
- Source: **to add**

### 3. MSMED Act "day of acceptance"
If the buyer raises a written objection within 15 days of delivery, the day of acceptance is the day the supplier resolves it. So the case workflow must get a written objection out within 15 days of the GRN date, and MSME payment is due at most 45 days from acceptance (D-034).
- Source: **to add** (the MSMED Act 2006 definitions and payment sections)

### 4. How long an invoice can stay pending in IMS
Up to the CGST Section 16(4) limit. Credit notes are stricter: they need an IMS action within one tax period, in force since the Oct 2025 tax period (D-034).
- Source: **to add** (CGST Act Section 16(4); the GSTN advisory on IMS credit notes)

### 5. Credit-note number series
A supplier's credit-note series can reuse numbers from its invoice series, so the unique key includes the document type (D-012, [ADR-0003](adr/0003-duplicate-guarantee-in-the-database.md)).
- Source: **to add** (the CGST Rules on invoice and credit-note numbering, or real supplier samples)
