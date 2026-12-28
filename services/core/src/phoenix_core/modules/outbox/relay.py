import json
import logging
import threading
from collections.abc import Sequence
from functools import partial
from uuid import UUID

from confluent_kafka import Producer
from sqlalchemy import Engine, Row

from phoenix_core.modules.outbox.repository import fetch_unsent, mark_sent

log = logging.getLogger("phoenix.core.outbox")


def build_message(row: Row) -> bytes:
    message = row.payload | {
        "event_id": str(row.event_id),
        "occurred_at": row.occurred_at.isoformat(),
        "correlation_id": str(row.correlation_id),
        "schema_version": row.schema_version,
    }
    return json.dumps(message).encode()


def publish(producer: Producer, rows: Sequence[Row]) -> list[UUID]:
    delivered = []

    def on_delivery(event_id, error, _message):
        if error is None:
            delivered.append(event_id)

    for row in rows:
        producer.produce(
            row.topic,
            key=row.message_key,
            value=build_message(row),
            on_delivery=partial(on_delivery, row.event_id),
            headers=[("traceparent", row.traceparent)] if row.traceparent else None,
        )

    producer.flush(10)
    return delivered


def relay_once(engine: Engine, producer: Producer, limit: int = 100) -> int:
    with engine.begin() as conn:
        rows = fetch_unsent(conn, limit)
        delivered = publish(producer, rows)
        for event_id in delivered:
            mark_sent(conn, event_id)
    return len(delivered)


def run_relay(engine: Engine, producer: Producer, stop: threading.Event) -> None:
    while not stop.is_set():
        try:
            sent = relay_once(engine, producer)
        except Exception:
            log.exception("sending failed, will retry")
            sent = 0
        if sent == 0:
            stop.wait(1)
