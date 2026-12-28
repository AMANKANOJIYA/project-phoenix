from uuid import uuid4

from phoenix_core.modules.outbox.repository import (
    NewEvent,
    add_event,
    fetch_unsent,
    mark_processed,
    mark_sent,
)
from sqlalchemy import Connection, Engine, text


def make_event(**changes) -> NewEvent:
    values = {
        "entity_id": "ABC",
        "topic": "case.opened",
        "message_key": str(uuid4()),
        "payload": {},
        "schema_version": 1,
        "correlation_id": uuid4(),
        "traceparent": None,
    }
    return NewEvent(**(values | changes))


def test_event_is_saved(conn: Connection):
    payload = {"name": "this is a payload"}
    event = add_event(conn, make_event(payload=payload))
    row = conn.execute(text("SELECT event_id, payload, sent_at FROM outbox.event")).one()
    assert row.event_id == event
    assert row.payload == payload
    assert row.sent_at is None


def test_rollback_saves_no_event(engine: Engine):
    with engine.connect() as conn:
        add_event(conn, make_event())
        conn.rollback()

    with engine.connect() as conn:
        count = conn.execute(text("SELECT count(*) FROM outbox.event")).scalar_one()

    assert count == 0


def test_fetch_unsent_returns_oldest_first(conn: Connection):
    ids = [add_event(conn, make_event()) for _ in range(3)]
    rows = fetch_unsent(conn, limit=2)
    assert [row.event_id for row in rows] == ids[:2]


def test_sent_event_is_not_fetched_again(conn: Connection):
    ids = [add_event(conn, make_event()) for _ in range(2)]
    mark_sent(conn, ids[0])
    rows = fetch_unsent(conn, limit=10)
    assert [row.event_id for row in rows] == [ids[1]]


def test_repeated_event_is_not_new(conn: Connection):
    event_id = uuid4()
    first = mark_processed(conn, "consumer1", event_id)
    second = mark_processed(conn, "consumer1", event_id)
    assert first is True
    assert second is False


def test_each_consumer_processes_the_event(conn: Connection):
    event_id = uuid4()
    first = mark_processed(conn, "consumer2", event_id)
    second = mark_processed(conn, "consumer3", event_id)
    assert first is True and second is True
