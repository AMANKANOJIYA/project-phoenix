# Sprint 1: walking skeleton

Sprint dates: 28 Dec – 3 Jan. Review held 1 Jan 2027.

**Goal:** an e-invoice JSON and an emailed PDF enter, are stored once, and show up in Postgres with one trace across Go and Python.

**Result: partly met.** All the planned build stories are merged, and the goal holds for e-invoices. Emailed PDFs are stored and announced on Kafka, but they do not reach Postgres yet.

| | Stored | Sent to Kafka | In Postgres | One trace |
|---|---|---|---|---|
| E-invoice JSON | Yes | Yes | Yes | Yes |
| Emailed PDF | Yes | Yes | No: core skips it until `extraction-workers` (Sprint 3) | Code in place, not checked by hand |

![One trace across Go and Python](../images/trace-go-to-python.png)

## Where we are

```
supplier
   |  e-invoice (webhook) or email with a PDF (inbox)
   v
ingestion-gateway (Go)  ---> object storage: the raw file      WORKS
   |
   v
Kafka: submission.received                                     WORKS
   |
   v
core-workers (Python)
   |-- e-invoice --> Postgres: submission + invoice            WORKS
   |-- PDF -------> skipped                                    SPRINT 3
   |-- failed 3 times --> submission.received.dlq              WORKS
   v
outbox table --> relay --> Kafka                               BUILT, NOT USED YET
   |
   v
validation, matching, cases                                    SPRINT 2
```

## What was built

| Story | What | PR |
|---|---|---|
| W1-01 | Local stack running, memory use recorded | #25 |
| W1-02 | Default decisions confirmed | #27 |
| W1-03 | Core database schema | #28 |
| W1-04 | Invoice-number normaliser | #29 |
| W1-05 | Insert-or-link for duplicate invoices | #30 |
| W1-06 | Transactional outbox and relay | #31 |
| W1-07 | E-invoice webhook | #32 |
| W1-08 | Inbox poller | #33 |
| W1-09 | E-invoice consumer, with retries and a DLQ | #34 |
| W1-10 | One trace from Go to Python | #35 |
| W1-11 | Generator: 20 labelled cases | #36 |

## Known gaps

| Gap | What could happen |
|---|---|
| The unique key misses an invoice sent again without its zeros (`INV-0007`, `INV-7`) | We could pay twice. It catches 6 of the generator's 8 duplicates |
| Saving an invoice does not write an outbox event yet; only the tests do | Nothing after core would hear about a new invoice. Needed once Sprint 2 has a consumer |
| No alert or replay for the DLQ | A failed invoice waits until someone looks |
| Nothing checks that an invoice's amounts add up | A wrong total is saved |
| Invoice lines are not saved | Lines cannot be matched against a PO |
| A failed message is not marked as an error in its trace | Grafana shows it as normal; the error is only in the logs |

## Explanation gate

| Question | Result |
|---|---|
| Why does the unique key have no date in it? | Passed |
| What does the outbox prevent? | Passed on retry |

**To revisit in Sprint 2:** why an event that is sent twice does not create two invoices (`event_id` and `mark_processed`).

## Retro

**Keep:** small steps, with each one broken down and explained.

**Change:** it was hard to picture the whole flow while working on one piece.

**Try:** start each story with a map of the system: where we are, and what state each part is in.
