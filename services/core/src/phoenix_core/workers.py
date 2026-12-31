"""core-workers: same codebase as core-api, different entrypoint (D-022).

Runs the outbox relay (W1-06) and the e-invoice consumer (W1-09). Later: case timers (W2),
payment runs (W4)
"""

import logging
import signal
import threading

from confluent_kafka import Consumer, Producer
from sqlalchemy import create_engine

from phoenix_core.modules.intake.consumer import CONSUMER, run_consumer
from phoenix_core.modules.outbox.relay import run_relay
from phoenix_core.settings import get_settings
from phoenix_core.storage import RawStore
from phoenix_core.telemetry import setup_tracing

log = logging.getLogger("phoenix.core.workers")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    setup_tracing("core-workers")
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    settings = get_settings()
    engine = create_engine(
        settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    )
    producer = Producer(
        {
            "bootstrap.servers": settings.kafka_brokers,
            "enable.idempotence": True,
            "message.timeout.ms": 9000,
        }
    )
    consumer = Consumer(
        {
            "bootstrap.servers": settings.kafka_brokers,
            "group.id": CONSUMER,
            "enable.auto.commit": False,
            "auto.offset.reset": "earliest",
        }
    )
    dlq_producer = Producer({"bootstrap.servers": settings.kafka_brokers})
    intake = threading.Thread(
        target=run_consumer, args=(engine, RawStore(settings), consumer, dlq_producer, stop)
    )
    intake.start()
    log.info("core-workers started (kafka=%s); outbox relay running", settings.kafka_brokers)
    run_relay(engine, producer, stop)
    intake.join()
    log.info("core-workers stopped")
    engine.dispose()


if __name__ == "__main__":
    main()
