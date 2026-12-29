#!/usr/bin/env python3
"""Rate Limiter Benchmark & Core Implementations (Batch 4 P16 - Category G)
From-scratch Token Bucket, Leaky Bucket, Fixed Window Counter, and Sliding Window Log
rate limiters with deterministic clock injection, positive-cost validation, and monotonic timestamp guards.
"""
from __future__ import annotations

from collections import deque
from typing import Deque


class TokenBucket:
    def __init__(self, capacity: float, refill_per_sec: float, start_time: float = 0.0) -> None:
        if capacity <= 0 or refill_per_sec <= 0:
            raise ValueError("capacity and refill_per_sec must be positive")
        self.capacity = float(capacity)
        self.refill_per_sec = float(refill_per_sec)
        self.tokens = float(capacity)
        self.last_t = float(start_time)

    def allow(self, now: float, cost: float = 1.0) -> bool:
        if cost <= 0:
            raise ValueError("cost must be positive")
        if now < self.last_t:
            raise ValueError("timestamp must be monotonically non-decreasing")
        if now > self.last_t:
            self.tokens = min(self.capacity, self.tokens + (now - self.last_t) * self.refill_per_sec)
            self.last_t = now
        if self.tokens + 1e-12 >= cost:
            self.tokens = max(0.0, self.tokens - cost)
            return True
        return False


class FixedWindowLimiter:
    def __init__(self, limit: int, window_sec: float) -> None:
        if limit <= 0 or window_sec <= 0:
            raise ValueError("limit and window_sec must be positive")
        self.limit = limit
        self.window_sec = float(window_sec)
        self.cur_window: int | None = None
        self.last_t: float | None = None
        self.count = 0

    def allow(self, now: float) -> bool:
        if self.last_t is not None and now < self.last_t:
            raise ValueError("timestamp must be monotonically non-decreasing")
        self.last_t = now
        win = int(now // self.window_sec)
        if self.cur_window is None or win > self.cur_window:
            self.cur_window = win
            self.count = 0
        if self.count < self.limit:
            self.count += 1
            return True
        return False


class SlidingWindowLogLimiter:
    def __init__(self, limit: int, window_sec: float) -> None:
        if limit <= 0 or window_sec <= 0:
            raise ValueError("limit and window_sec must be positive")
        self.limit = limit
        self.window_sec = float(window_sec)
        self.log: Deque[float] = deque()
        self.last_t: float | None = None

    def allow(self, now: float) -> bool:
        if self.last_t is not None and now < self.last_t:
            raise ValueError("timestamp must be monotonically non-decreasing")
        self.last_t = now
        cutoff = now - self.window_sec
        while self.log and self.log[0] <= cutoff:
            self.log.popleft()
        if len(self.log) < self.limit:
            self.log.append(now)
            return True
        return False


class LeakyBucketLimiter:
    def __init__(self, capacity: float, leak_per_sec: float, start_time: float = 0.0) -> None:
        if capacity <= 0 or leak_per_sec <= 0:
            raise ValueError("capacity and leak_per_sec must be positive")
        self.capacity = float(capacity)
        self.leak_per_sec = float(leak_per_sec)
        self.water = 0.0
        self.last_t = float(start_time)

    def allow(self, now: float, cost: float = 1.0) -> bool:
        if cost <= 0:
            raise ValueError("cost must be positive")
        if now < self.last_t:
            raise ValueError("timestamp must be monotonically non-decreasing")
        if now > self.last_t:
            self.water = max(0.0, self.water - (now - self.last_t) * self.leak_per_sec)
            self.last_t = now
        if self.water + cost <= self.capacity + 1e-12:
            self.water += cost
            return True
        return False
