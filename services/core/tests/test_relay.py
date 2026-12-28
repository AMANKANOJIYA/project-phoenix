from typing import cast

import pytest
from confluent_kafka import Producer
from phoenix_core.modules.outbox import relay
from phoenix_core.modules.outbox.repository import add_event
from sqlalchemy import Engine
from test_outbox import make_event


class FakeProducer:
    def __init__(self, fail_keys=()):
        self.fail_keys = fail_keys
        self.sent = []

    def produce(self, topic, key, value, on_delivery, headers=None):
        self.sent.append(key)
        on_delivery("failed" if key in self.fail_keys else None, None)

    def flush(self, timeout):
        return 0


def test_unconfirmed_event_stays_unsent(engine: Engine):
    with engine.begin() as conn:
        for i in ["a", "b", "c"]:
            add_event(conn, make_event(message_key=i))
    first = FakeProducer(fail_keys=("c",))
    assert relay_batch(engine, first) == 2

    second = FakeProducer()
    assert relay_batch(engine, second) == 1
    assert second.sent == ["c"]


def test_crash_before_marking_sends_again(engine: Engine, monkeypatch):
    with engine.begin() as conn:
        add_event(conn, make_event(message_key="a"))
    producer = FakeProducer()

    def crash(*args):
        raise RuntimeError("crash")

    with monkeypatch.context() as patch:
        patch.setattr(relay, "mark_sent", crash)
        with pytest.raises(RuntimeError):
            relay_batch(engine, producer)

    assert relay_batch(engine, producer) == 1
    assert producer.sent == ["a", "a"]


def relay_batch(engine: Engine, producer: FakeProducer) -> int:
    return relay.relay_once(engine, cast(Producer, producer))
