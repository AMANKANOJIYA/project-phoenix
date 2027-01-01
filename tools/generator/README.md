# Data generator

Creates vendors, POs, GRNs and invoices (e-invoice JSON first, PDFs from Sprint 3) with injected exceptions and a ground-truth label per case (D-007). Seeds ERPNext and emails PDFs into the GreenMail inbox. Exception rates calibrated from BPI Challenge 2019 in Sprint 5.

## v0

`make seed` writes 20 cases to `data/generated/` (not committed; every run gives the same files):

| File | Contents |
|---|---|
| `vendors.json`, `purchase_orders.json`, `goods_receipts.json` | who we buy from, what was ordered, what arrived |
| `einvoices/case-NN.json` | one e-invoice per case |
| `labels.csv` | the right answer per case: `clean`, or `duplicate` and the case it copies |

12 cases are clean and 8 are duplicates: 2 exact copies, 2 in lower case, 2 with a short year, 2 with the zeros missing (`INV-0007` sent again as `INV-7`).

Cases 11 and 12 share a number but come from different vendors, so both are clean.

A label is the real answer, not what the code does today. The unique key catches 6 of the 8 duplicates; it treats the 2 with missing zeros as new invoices.

v0 only writes files. It does not load ERPNext or send emails yet.

Lands in: Sprint 1 (v0, `make seed`). Tier: scaffold, labels reviewed by Aman.
