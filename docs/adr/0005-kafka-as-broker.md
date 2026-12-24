# ADR-0005: Kafka as the message broker

- Status: Proposed (default chosen 24 Dec to unblock week 1; Aman to confirm or overturn)
- Date: 2026-12-24
- Register: D-013

## Context
Requirements from discovery: durable queue that survives restarts, dead-letter queue, replay after a bug fix, fan-out to several consumers, ordering per invoice key, consumers that tolerate at-least-once delivery, and it must run on a laptop next to everything else. Duplicate prevention is **not** a requirement on the broker (ADR-0003).

## Options considered
| Option | For | Against |
|---|---|---|
| **Kafka (KRaft, single node locally)** | Retained log gives replay; per-key ordering through partitions; fan-out through consumer groups; DLQ as topics; industry standard and on the learning list; already on the resume | Heaviest locally (~1 GB); operational concepts to learn (partitions, offsets, rebalances) |
| Redis Streams | Light; consumer groups | Memory-bound retention makes replay weaker; would add Redis without another reason |
| Postgres-backed queue | No new infrastructure; enough for tens of thousands of invoices a month | Weak fan-out and replay story; competes with core for DB load |

## Decision
Kafka 4.x in KRaft mode, one broker locally with a small heap. Topic per event type, key = submission or invoice id, a `.dlq` topic per consumer group. The transactional outbox stays mandatory. Honest framing: volume alone would not need Kafka; replay, fan-out and the learning goal decide it.

## Consequences
Idempotent consumers keyed on `event_id`; consumer lag and oldest-message-age metrics; the Postgres queue remains the documented fallback if RAM becomes the blocker.

## How to explain it in an interview
I chose Kafka for replay and fan-out, and because I wanted to learn it properly; I'd say openly that a Postgres queue would carry this volume.
