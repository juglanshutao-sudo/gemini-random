"""AVL-Balanced Augmented Interval Tree (Insert + Delete) & 1D Sweep-Line Engine (V2)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple


@dataclass(frozen=True, order=True)
class Interval:
    low: float
    high: float
    label: str = ""

    def __post_init__(self) -> None:
        if math.isnan(self.low) or math.isnan(self.high) or self.low > self.high:
            raise ValueError(f"Invalid interval [{self.low}, {self.high}]")

    def overlaps(self, other: "Interval") -> bool:
        return self.low <= other.high and other.low <= self.high


class _Node:
    __slots__ = ("iv", "max_high", "height", "left", "right")

    def __init__(self, iv: Interval) -> None:
        self.iv = iv
        self.max_high = iv.high
        self.height = 1
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None


class AugmentedIntervalTree:
    def __init__(self) -> None:
        self.root: Optional[_Node] = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _h(n: Optional[_Node]) -> int:
        return n.height if n else 0

    @staticmethod
    def _update(n: _Node) -> None:
        n.height = 1 + max(AugmentedIntervalTree._h(n.left), AugmentedIntervalTree._h(n.right))
        mh = n.iv.high
        if n.left and n.left.max_high > mh:
            mh = n.left.max_high
        if n.right and n.right.max_high > mh:
            mh = n.right.max_high
        n.max_high = mh

    def _rot_right(self, y: _Node) -> _Node:
        x = y.left
        assert x is not None
        y.left = x.right
        x.right = y
        self._update(y)
        self._update(x)
        return x

    def _rot_left(self, x: _Node) -> _Node:
        y = x.right
        assert y is not None
        x.right = y.left
        y.left = x
        self._update(x)
        self._update(y)
        return y

    def _rebalance(self, n: _Node) -> _Node:
        self._update(n)
        bal = self._h(n.left) - self._h(n.right)
        if bal > 1:
            assert n.left is not None
            if self._h(n.left.left) < self._h(n.left.right):
                n.left = self._rot_left(n.left)
            return self._rot_right(n)
        if bal < -1:
            assert n.right is not None
            if self._h(n.right.right) < self._h(n.right.left):
                n.right = self._rot_right(n.right)
            return self._rot_left(n)
        return n

    def insert(self, iv: Interval) -> None:
        def _ins(n: Optional[_Node]) -> _Node:
            if n is None:
                self._size += 1
                return _Node(iv)
            if (iv.low, iv.high, iv.label) < (n.iv.low, n.iv.high, n.iv.label):
                n.left = _ins(n.left)
            else:
                n.right = _ins(n.right)
            return self._rebalance(n)
        self.root = _ins(self.root)

    def delete(self, iv: Interval) -> bool:
        """Delete one matching interval and rebalance AVL + max_high invariants."""
        removed = False
        key = (iv.low, iv.high, iv.label)

        def _min_node(n: _Node) -> _Node:
            while n.left is not None:
                n = n.left
            return n

        def _del(n: Optional[_Node], target_key) -> Optional[_Node]:
            nonlocal removed
            if n is None:
                return None
            nkey = (n.iv.low, n.iv.high, n.iv.label)
            if target_key < nkey:
                n.left = _del(n.left, target_key)
            elif target_key > nkey:
                n.right = _del(n.right, target_key)
            else:
                removed = True
                if n.left is None:
                    return n.right
                if n.right is None:
                    return n.left
                succ = _min_node(n.right)
                n.iv = succ.iv
                n.right = _del(n.right, (succ.iv.low, succ.iv.high, succ.iv.label))
            return self._rebalance(n)

        self.root = _del(self.root, key)
        if removed:
            self._size -= 1
        return removed

    def query_overlap(self, target: Interval) -> List[Interval]:
        out: List[Interval] = []
        def _q(n: Optional[_Node]) -> None:
            if n is None or n.max_high < target.low:
                return
            if n.left and n.left.max_high >= target.low:
                _q(n.left)
            if n.iv.overlaps(target):
                out.append(n.iv)
            if n.iv.low <= target.high:
                _q(n.right)
        _q(self.root)
        return out

    def stab(self, point: float) -> List[Interval]:
        return self.query_overlap(Interval(point, point))


def sweep_line_max_overlap(intervals: Sequence[Interval]) -> Tuple[int, Optional[float]]:
    if not intervals:
        return 0, None
    events: List[Tuple[float, int]] = []
    for iv in intervals:
        events.append((iv.low, 0))
        events.append((iv.high, 1))
    events.sort()
    cur = best = 0
    best_x: Optional[float] = None
    for x, kind in events:
        if kind == 0:
            cur += 1
            if cur > best:
                best = cur
                best_x = x
        else:
            cur -= 1
    return best, best_x


def sweep_line_merge_union(intervals: Sequence[Interval]) -> List[Interval]:
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda iv: (iv.low, iv.high))
    merged = [Interval(ordered[0].low, ordered[0].high)]
    for iv in ordered[1:]:
        if iv.low <= merged[-1].high:
            merged[-1] = Interval(merged[-1].low, max(merged[-1].high, iv.high))
        else:
            merged.append(Interval(iv.low, iv.high))
    return merged
