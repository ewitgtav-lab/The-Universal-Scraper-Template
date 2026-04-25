from __future__ import annotations

import random
import time


def random_delay(min_seconds: float, max_seconds: float) -> float:
    if min_seconds < 0 or max_seconds < 0:
        raise ValueError("Delay seconds must be non-negative.")
    if max_seconds < min_seconds:
        min_seconds, max_seconds = max_seconds, min_seconds
    seconds = random.uniform(min_seconds, max_seconds)
    time.sleep(seconds)
    return seconds
