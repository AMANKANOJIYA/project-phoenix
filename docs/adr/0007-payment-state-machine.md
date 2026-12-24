# ADR-0007: Payment state machine with OUTCOME_UNKNOWN

- Status: Accepted
- Date: 2026-12-21
- Register: D-028

## Context
The bank can time out after receiving a payment file. The money may or may not have moved. Blind retries pay twice.

## Decision
```
CREATED → SUBMITTED → ACCEPTED → SETTLED
                    ↘ REJECTED → retry with SAME key, or human
                    ↘ OUTCOME_UNKNOWN → query status by OUR key
                                          ├─ found: ACCEPTED/SETTLED
                                          ├─ not found: resend, SAME key
                                          └─ still unknown after N min: alert a person
Daily: reconcile bank statement ↔ instructions → mismatch = alert
```
One live instruction per invoice (unique partial index). A new instruction only after a cancellation is confirmed.

## Consequences
The bank simulator must be able to inject timeout-after-accept (FT-06). UI and reports show "payment outcome unknown", never "failed" or "paid", until resolved.

## How to explain it in an interview
Prevent with idempotency, detect with reconciliation. Systems that move money always have both.
