import json
import logging
import threading
import time
from uuid import UUID

from confluent_kafka import Consumer, Message, Producer
from opentelemetry import propagate, trace
from opentelemetry.context import Context
from sqlalchemy import Engine

from phoenix_core.modules.intake.einvoice import parse_einvoice
from phoenix_core.modules.intake.repository import NewSubmission, link_submission, record_submission
from phoenix_core.modules.invoices.repository import insert_or_link
from phoenix_core.modules.outbox.repository import mark_processed
from phoenix_core.storage import RawStore

CONSUMER = "core-einvoice"
MAX_ATTEMPTS = 3
TOPIC = "submission.received"

log = logging.getLogger("phoenix.core.intake")
tracer = trace.get_tracer("phoenix.core.intake")


def handle_submission(engine: Engine, store: RawStore, message: bytes) -> None:
    event = json.loads(message)
    if event["source"] != "EINVOICE":
        return
    raw = store.read(event["object_key"])
    invoice = parse_einvoice(raw, event["entity_id"])
    submission = NewSubmission(
        submission_id=UUID(event["submission_id"]),
        entity_id=event["entity_id"],
        source="EINVOICE",
        object_key=event["object_key"],
        file_sha256=event["file_sha256"],
        message_id=None,
        message_time=None,
    )
    with engine.begin() as conn:
        if not mark_processed(conn, CONSUMER, UUID(event["event_id"])):
            return
        submission_id = record_submission(conn, submission)
        if not submission_id:
            return
        result = insert_or_link(conn, invoice)
        link_submission(conn, submission_id, result.invoice_id, result.outcome)


def handle_with_retry(engine: Engine, store: RawStore, message: bytes) -> bool:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            handle_submission(engine, store, message)
            return True
        except Exception:
            log.exception("attempt %s of %s failed", attempt, MAX_ATTEMPTS)
            if attempt < MAX_ATTEMPTS:
                time.sleep(attempt)
    return False


def send_to_dlq(producer: Producer, message: Message) -> None:
    results = []
    producer.produce(
        f"{message.topic()}.dlq",
        key=message.key(),
        value=message.value(),
        headers=message.headers(),
        on_delivery=lambda error, _message: results.append(error),
    )
    producer.flush(10)
    if results != [None]:
        raise RuntimeError(f"could not move message to the dlq: {results}")


def trace_context(message: Message) -> Context:
    headers = {key: value.decode() for key, value in message.headers() or [] if value}
    return propagate.extract(headers)


def run_consumer(
    engine: Engine, store: RawStore, consumer: Consumer, producer: Producer, stop: threading.Event
) -> None:
    consumer.subscribe([TOPIC])
    try:
        while not stop.is_set():
            message = consumer.poll(1)
            if message is None:
                continue
            if message.error():
                log.error("kafka error: %s", message.error())
                continue
            with tracer.start_as_current_span("process submission", context=trace_context(message)):
                if not handle_with_retry(engine, store, message.value()):
                    send_to_dlq(producer, message)
            consumer.commit(message, asynchronous=False)
    finally:
        consumer.close()
        stop.set()
