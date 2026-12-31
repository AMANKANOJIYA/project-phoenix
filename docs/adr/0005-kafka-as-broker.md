# ADR-0005: Kafka as the message broker

- Status: Accepted (agreed 25 Dec; was the 24 Dec default)
- Date: 2026-12-24, amended 2026-12-25 (dead-letter handling, partition keys, volume), 2026-12-31 (N = 3)
- Register: D-013

## Context
Requirements from discovery: durable queue that survives restarts, a place to park messages that keep failing, replay after a bug fix, fan-out to several consumers, ordering per invoice key, consumers that tolerate at-least-once delivery, and it must run on a laptop next to everything else. Duplicate prevention is **not** a requirement on the broker (ADR-0003).

Volume is not a reason either: about 1,000 invoices/month (NFR-02), or 10,000 at the 10× design point, is a few hundred a day. A Postgres-backed queue would carry it.

## Options considered
| Option | For | Against |
|---|---|---|
| **Kafka (KRaft, single node locally)** | Retained log gives replay; per-key ordering through partitions; fan-out through consumer groups; industry standard and on the learning list; already on the resume | Heaviest locally (~1 GB); operational concepts to learn (partitions, offsets, rebalances); no built-in dead-letter queue, so we build that in the consumers |
| Redis Streams | Light; consumer groups | Memory-bound retention makes replay weaker; would add Redis without another reason |
| Postgres-backed queue | No new infrastructure; enough for tens of thousands of invoices a month | Weak fan-out and replay story; competes with core for DB load |

## Decision
Kafka 4.x in KRaft mode, one broker locally with a small heap. One topic per event type. The transactional outbox stays mandatory. The reasons are replay, fan-out, per-key ordering and the learning goal, not volume.

**Partition key:** `submission_id` before extraction (no invoice exists yet), `invoice_id` after. Kafka orders messages only within one partition of one topic, so ordering holds per key within a topic, not across topics or across the change of key.

**Dead letters:** Kafka has no built-in dead-letter queue; it is a consumer-side pattern. After N failed attempts, the consumer publishes the message to `<topic>.dlq` and only then commits the offset, so one bad message cannot block its partition and none is lost.

## Consequences
Every consumer needs the retry count, the publish to `<topic>.dlq` and an alert on DLQ depth; N = 3, with waits of 1 s and 2 s in between, set by the first consumer (W1-09). An outage longer than a few seconds therefore also moves good messages to the DLQ, and they must be replayed. Replaying from a DLQ can deliver a message late and out of order. Idempotent consumers keyed on `event_id`; consumer lag and oldest-message-age metrics; the Postgres queue remains the documented fallback if RAM becomes the blocker.

## How to explain it in an interview
I chose Kafka for replay, fan-out and per-key ordering, and because I wanted to learn it properly; about 1,000 invoices a month doesn't need it, and a Postgres queue would carry that volume. Kafka has no dead-letter queue of its own, so my consumers publish to a `.dlq` topic after N failed attempts.
