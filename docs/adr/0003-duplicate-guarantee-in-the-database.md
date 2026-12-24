# ADR-0003: Duplicate guarantee in the database

- Status: Accepted
- Date: 2026-12-21
- Register: D-012, D-014

## Context
The same invoice can arrive by email and e-invoice seconds apart and be processed by two workers at once. An application-level check-then-insert is a TOCTOU race. Kafka ordering does not give uniqueness, and some routes (manual entry, ERP sync) bypass Kafka.

## Decision
1. `UNIQUE (entity_id, supplier_gstin, invoice_no_norm, fiscal_year)` on `invoices.invoice`. Conservative normalisation (uppercase, trim, collapse whitespace, normalise the year only when the last segment looks like a year, keep separators between digit groups). Date is not in the key.
2. Submission ≠ invoice: the losing insert records its copy as a submission linked to the existing invoice, compares content, holds a content mismatch for a person, and acknowledges the message.
3. Second layer at payment: one live payment instruction per invoice plus an idempotency key to the bank.
4. Fuzzy layer with aggressive normalisation only flags for review; it never blocks.

## Consequences
A false merge silently drops a real invoice, which is worse than a missed duplicate (caught by layer 2 and reconciliation), so the hard key stays conservative. Research item 5 (credit-note numbering) may add a document-type column.

## How to explain it in an interview
The database is the only component that can take two simultaneous writes and refuse one atomically, so it is the arbiter of uniqueness. The second copy isn't an error; it's information, recorded as a linked submission.
