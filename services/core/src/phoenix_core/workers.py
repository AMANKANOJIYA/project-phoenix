"""core-workers: same codebase as core-api, different entrypoint (D-022).

Will run: the outbox relay (W1-06), event consumers (W1-09), case timers (W2),
payment runs (W4). Until then it starts, logs, and waits for a stop signal.
"""

import logging
import signal
import threading

from phoenix_core.settings import get_settings
from phoenix_core.telemetry import setup_tracing

log = logging.getLogger("phoenix.core.workers")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    setup_tracing("core-workers")
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    log.info(
        "core-workers started (kafka=%s); no consumers registered yet", get_settings().kafka_brokers
    )
    stop.wait()
    log.info("core-workers stopped")


if __name__ == "__main__":
    main()
