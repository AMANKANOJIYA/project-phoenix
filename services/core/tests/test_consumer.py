import json
from uuid import uuid4

import pytest
from phoenix_core.modules.intake import consumer
from phoenix_core.modules.intake.consumer import handle_submission
from sqlalchemy import Engine, text
from test_einvoice import sample


class FakeStore:
    """Returns the same file for every key."""

    def __init__(self, raw: bytes) -> None:
        self.raw = raw

    def read(self, object_key: str) -> bytes:
        return self.raw


def make_message(**changes) -> bytes:
    values = {
        "event_id": str(uuid4()),
        "submission_id": str(uuid4()),
        "entity_id": "ENT-1",
        "source": "EINVOICE",
        "object_key": "einvoices/abc.json",
        "file_sha256": "abc",
    }
    return json.dumps(values | changes).encode()


def saved(engine: Engine) -> dict[str, int]:
    tables = {
        "invoices": "invoices.invoice",
        "submissions": "intake.submission",
        "events": "outbox.processed_event",
    }
    with engine.connect() as conn:
        return {
            name: conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()
            for name, table in tables.items()
        }


def test_new_einvoice_is_saved_and_linked(engine: Engine):
    handle_submission(engine, FakeStore(sample()), make_message())

    assert saved(engine) == {"invoices": 1, "submissions": 1, "events": 1}
    with engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM intake.submission")).scalar_one() == "LINKED"


def test_same_event_twice_changes_nothing(engine: Engine):
    message = make_message()
    handle_submission(engine, FakeStore(sample()), message)
    handle_submission(engine, FakeStore(sample()), message)

    assert saved(engine) == {"invoices": 1, "submissions": 1, "events": 1}


def test_two_copies_of_one_invoice(engine: Engine):
    handle_submission(engine, FakeStore(sample()), make_message())
    handle_submission(engine, FakeStore(sample()), make_message())

    assert saved(engine) == {"invoices": 1, "submissions": 2, "events": 2}


def test_same_submission_in_a_new_event(engine: Engine):
    submission_id = str(uuid4())
    handle_submission(engine, FakeStore(sample()), make_message(submission_id=submission_id))
    handle_submission(engine, FakeStore(sample()), make_message(submission_id=submission_id))

    assert saved(engine) == {"invoices": 1, "submissions": 1, "events": 2}


def test_emailed_pdf_is_left_for_extraction(engine: Engine):
    handle_submission(engine, FakeStore(b"%PDF-"), make_message(source="EMAIL"))

    assert saved(engine) == {"invoices": 0, "submissions": 0, "events": 0}


def test_crash_halfway_saves_nothing_and_can_be_retried(engine: Engine, monkeypatch):
    def crash(*_):
        raise RuntimeError("crash")

    message = make_message()
    with monkeypatch.context() as patch:
        patch.setattr(consumer, "link_submission", crash)
        with pytest.raises(RuntimeError):
            handle_submission(engine, FakeStore(sample()), message)
    assert saved(engine) == {"invoices": 0, "submissions": 0, "events": 0}

    handle_submission(engine, FakeStore(sample()), message)
    assert saved(engine) == {"invoices": 1, "submissions": 1, "events": 1}


@pytest.mark.parametrize(
    ("failures", "handled", "calls"),
    [(0, True, 1), (2, True, 3), (3, False, 3)],
)
def test_retry_gives_up_after_three_attempts(monkeypatch, failures, handled, calls):
    attempts = []

    def fail_at_first(*_):
        attempts.append(1)
        if len(attempts) <= failures:
            raise RuntimeError("temporary")

    monkeypatch.setattr(consumer, "handle_submission", fail_at_first)
    monkeypatch.setattr(consumer.time, "sleep", lambda _: None)

    assert consumer.handle_with_retry(None, None, b"") is handled
    assert len(attempts) == calls
