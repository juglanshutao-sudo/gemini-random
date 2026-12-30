"""Hierarchical Hashed Timing Wheel (Varghese & Lauck, 1997) O(1) timer scheduler."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class _TimerEntry:
    timer_id: int
    deadline: int
    callback: Callable[[int], None]
    interval: int = 0  # >0 for periodic timers
    cancelled: bool = False


class HierarchicalTimingWheel:
    """Multi-level cascading timing wheel with O(1) schedule, O(1) cancel, and O(1) amortized tick."""

    def __init__(self, wheel_sizes: Tuple[int, ...] = (64, 64, 64)):
        if not wheel_sizes or any(sz < 2 for sz in wheel_sizes):
            raise ValueError("All wheel_sizes must be >= 2.")
        self.wheel_sizes = wheel_sizes
        self.levels = len(wheel_sizes)
        self.current_tick = 0
        self._next_id = 1
        self._entries: Dict[int, _TimerEntry] = {}

        # Compute tick span per slot at each level: spans[0]=1, spans[1]=sz0, spans[2]=sz0*sz1
        self.slot_spans: List[int] = [1]
        for sz in wheel_sizes[:-1]:
            self.slot_spans.append(self.slot_spans[-1] * sz)
        self.max_span = self.slot_spans[-1] * wheel_sizes[-1]

        self.wheels: List[List[List[_TimerEntry]]] = [
            [[] for _ in range(sz)] for sz in wheel_sizes
        ]
        self.overflow: List[_TimerEntry] = []

    def schedule(self, delay: int, callback: Callable[[int], None], interval: int = 0) -> int:
        if delay < 0:
            raise ValueError("delay must be non-negative")
        if interval < 0:
            raise ValueError("interval must be non-negative")
        tid = self._next_id
        self._next_id += 1
        entry = _TimerEntry(
            timer_id=tid,
            deadline=self.current_tick + delay,
            callback=callback,
            interval=interval,
        )
        self._entries[tid] = entry
        self._insert(entry)
        return tid

    def cancel(self, timer_id: int) -> bool:
        entry = self._entries.pop(timer_id, None)
        if entry is None or entry.cancelled:
            return False
        entry.cancelled = True
        return True

    def _insert(self, entry: _TimerEntry) -> None:
        delta = max(0, entry.deadline - self.current_tick)
        for lvl in range(self.levels):
            level_range = self.slot_spans[lvl] * self.wheel_sizes[lvl]
            if delta < level_range:
                slot = (entry.deadline // self.slot_spans[lvl]) % self.wheel_sizes[lvl]
                self.wheels[lvl][slot].append(entry)
                return
        self.overflow.append(entry)

    def _cascade(self, level: int) -> None:
        if level >= self.levels:
            remaining = []
            for e in self.overflow:
                if e.cancelled:
                    continue
                if e.deadline - self.current_tick < self.max_span:
                    self._insert(e)
                else:
                    remaining.append(e)
            self.overflow = remaining
            return

        slot = (self.current_tick // self.slot_spans[level]) % self.wheel_sizes[level]
        bucket = self.wheels[level][slot]
        self.wheels[level][slot] = []
        for entry in bucket:
            if not entry.cancelled:
                self._insert(entry)

    def tick(self, steps: int = 1) -> int:
        """Advance current_tick by `steps` and fire all due timers. Returns number of fired callbacks."""
        fired = 0
        for _ in range(steps):
            # Fire timers due at current_tick first
            slot0 = self.current_tick % self.wheel_sizes[0]
            bucket = self.wheels[0][slot0]
            self.wheels[0][slot0] = []
            for entry in bucket:
                if entry.cancelled:
                    continue
                self._entries.pop(entry.timer_id, None)
                entry.callback(self.current_tick)
                fired += 1
                if entry.interval > 0 and not entry.cancelled:
                    entry.deadline = self.current_tick + entry.interval
                    self._entries[entry.timer_id] = entry
                    self._insert(entry)

            self.current_tick += 1
            # Cascade upper wheels whenever lower wheel wraps around
            for lvl in range(1, self.levels + 1):
                span = self.slot_spans[lvl - 1] * self.wheel_sizes[lvl - 1]
                if self.current_tick % span == 0:
                    self._cascade(lvl)
        return fired

    @property
    def active_count(self) -> int:
        return len(self._entries)
