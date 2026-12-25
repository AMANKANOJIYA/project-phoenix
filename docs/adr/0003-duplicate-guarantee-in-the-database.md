# ADR-0003: Duplicate guarantee in the database

- Status: Accepted
- Date: 2026-12-21, amended 2026-12-25 (document type added to the key)
- Register: D-012, D-014

## Context
The same invoice can arrive by email and e-invoice seconds apart and be processed by two workers at once. An application-level check-then-insert is a TOCTOU race. Kafka ordering does not give uniqueness, and some routes (manual entry, ERP sync) bypass Kafka.

Suppliers number credit notes in their own series, which can reuse numbers from the invoice series: invoice `001/26-27` and credit note `001/26-27` from one supplier in one year are two different documents. Without the document type in the key, the second would be treated as a copy of the first.

## Decision
1. `UNIQUE (entity_id, supplier_gstin, document_type, invoice_no_norm, fiscal_year)` on `invoices.invoice`. Conservative normalisation (uppercase, trim, collapse whitespace, normalise the year only when the last segment looks like a year, keep separators between digit groups). Date is not in the key.
2. Submission ≠ invoice: the losing insert records its copy as a submission linked to the existing invoice, compares content, holds a content mismatch for a person, and acknowledges the message.
3. Second layer at payment: one live payment instruction per invoice plus an idempotency key to the bank.
4. Fuzzy layer with aggressive normalisation only flags for review; it never blocks.

## Consequences
A false merge silently drops a real invoice, which is worse than a missed duplicate (caught by layer 2 and reconciliation), so the hard key stays conservative.

Every route must set `document_type` before the insert, and it must be `NOT NULL`: Postgres treats NULLs as distinct in a unique constraint, so a NULL would silently bypass the key. A misclassified document (a credit note read as an invoice) is also keyed wrongly, so document type is an identity field to validate, not a display label.

## How to explain it in an interview
The database is the only component that can take two simultaneous writes and refuse one atomically, so it is the arbiter of uniqueness. The second copy isn't an error; it's information, recorded as a linked submission.
