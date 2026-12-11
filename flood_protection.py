import time
import logging
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class FloodProtection:
    """Prosta ochrona antyflood (na kanał/nick)."""

    def __init__(self, max_messages=2, time_window=15, min_delay=3.0):
        self.max_messages = max_messages
        self.time_window = time_window
        self.min_delay = min_delay
        self.message_history = defaultdict(lambda: deque(maxlen=max_messages))
        self.last_message_time = {}

    def can_send(self, target: str) -> bool:
        now = time.time()
        last = self.last_message_time.get(target)
        if last and (now - last) < self.min_delay:
            return False

        dq = self.message_history[target]
        cutoff = now - self.time_window
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= self.max_messages:
            return False
        return True

    def record(self, target: str):
        now = time.time()
        self.message_history[target].append(now)
        self.last_message_time[target] = now


flood_protection = FloodProtection()
