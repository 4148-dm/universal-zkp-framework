from __future__ import annotations

import random
import time
from typing import Callable

from python_simulation.core.entities import Message
from python_simulation.core.metrics_collector import MetricsCollector

class EventDrivenNetwork:
    def __init__(self, base_latency_ms: int = 20, jitter_ms: int = 15) -> None:
        self.base_latency_ms = base_latency_ms
        self.jitter_ms = jitter_ms

    def send(
        self,
        msg: Message,
        metrics: MetricsCollector,
        on_receive: Callable[[Message], None],
    ) -> None:

        delay = (
            self.base_latency_ms + random.randint(0, self.jitter_ms)
        ) / 1000.0

        time.sleep(delay)

        metrics.record_message(
            msg.payload.get("domain", "unknown")
        )

        on_receive(msg)
