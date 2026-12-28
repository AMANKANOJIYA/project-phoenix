import json
from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Connection, Row, text


@dataclass(frozen=True)
class NewEvent:
    entity_id: str
    topic: str
    message_key: str
    payload: dict
    schema_version: int
    correlation_id: UUID
    traceparent: str | None


def add_event(conn: Connection, event: NewEvent) -> UUID:
    return conn.execute(
        text(
            """
            INSERT INTO outbox.event ( entity_id, topic,
            message_key,payload,schema_version,correlation_id, traceparent)
            VALUES ( :entity_id, :topic,
            :message_key,CAST(:payload AS jsonb),:schema_version,:correlation_id,:traceparent)
            RETURNING event_id
"""
        ),
        vars(event) | {"payload": json.dumps(event.payload)},
    ).scalar_one()


def fetch_unsent(conn: Connection, limit: int) -> Sequence[Row]:
    return conn.execute(
        text("""
            SELECT id, event_id, entity_id,topic, message_key,payload,schema_version,correlation_id
            ,traceparent,occurred_at
            FROM outbox.event
            WHERE sent_at IS NULL
            ORDER BY id
            LIMIT :limit
            FOR UPDATE SKIP LOCKED
        """),
        {"limit": limit},
    ).all()


def mark_sent(conn: Connection, event_id: UUID) -> None:
    conn.execute(
        text("UPDATE outbox.event SET sent_at = now() WHERE event_id = :event_id"),
        {"event_id": event_id},
    )


def mark_processed(conn: Connection, consumer: str, event_id: UUID) -> bool:
    result = conn.execute(
        text("""
            INSERT INTO outbox.processed_event (consumer, event_id)
            VALUES (:consumer, :event_id)
            ON CONFLICT (consumer, event_id) DO NOTHING
        """),
        {"consumer": consumer, "event_id": event_id},
    )
    return result.rowcount == 1
