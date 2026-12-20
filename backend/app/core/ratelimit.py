"""Простое ограничение частоты в памяти процесса.

ОГРАНИЧЕНИЕ: работает только в пределах одного процесса. При нескольких воркерах
или репликах нужен общий счётчик (Redis) — добавлять только при реальной необходимости.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque

from .errors import ApiError


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window: float = 60.0, now: float | None = None) -> None:
        current = time.monotonic() if now is None else now
        hits = self._hits[key]
        while hits and hits[0] <= current - window:
            hits.popleft()
        if len(hits) >= limit:
            raise ApiError(429, "rate_limited", "Слишком много запросов, попробуйте позже")
        hits.append(current)

    def reset(self) -> None:
        self._hits.clear()


limiter = RateLimiter()
