"""Atkinson-Sack-Santoro-Strothotte Min-Max Heap (Double-Ended Priority Queue) with -O-safe verifier."""

from __future__ import annotations

from typing import Generic, Iterable, List, TypeVar

T = TypeVar("T")


class MinMaxHeap(Generic[T]):
    """In-place array Double-Ended Priority Queue: O(1) peek min/max, O(log n) push & pop min/max."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._a: List[T] = list(items)
        for i in range(len(self._a) // 2 - 1, -1, -1):
            self._push_down(i)

    def __len__(self) -> int:
        return len(self._a)

    @staticmethod
    def _is_min_level(idx: int) -> bool:
        return ((idx + 1).bit_length() - 1) % 2 == 0

    def peek_min(self) -> T:
        if not self._a:
            raise IndexError("peek_min from empty MinMaxHeap")
        return self._a[0]

    def peek_max(self) -> T:
        n = len(self._a)
        if n == 0:
            raise IndexError("peek_max from empty MinMaxHeap")
        if n == 1:
            return self._a[0]
        if n == 2:
            return self._a[1]
        return self._a[1] if self._a[1] >= self._a[2] else self._a[2]

    def push(self, item: T) -> None:
        self._a.append(item)
        self._push_up(len(self._a) - 1)

    def pop_min(self) -> T:
        if not self._a:
            raise IndexError("pop_min from empty MinMaxHeap")
        top = self._a[0]
        last = self._a.pop()
        if self._a:
            self._a[0] = last
            self._push_down(0)
        return top

    def pop_max(self) -> T:
        n = len(self._a)
        if n == 0:
            raise IndexError("pop_max from empty MinMaxHeap")
        if n == 1:
            return self._a.pop()
        max_idx = 1 if (n == 2 or self._a[1] >= self._a[2]) else 2
        top = self._a[max_idx]
        last = self._a.pop()
        if max_idx < len(self._a):
            self._a[max_idx] = last
            self._push_down(max_idx)
        return top

    def _push_up(self, i: int) -> None:
        if i == 0:
            return
        parent = (i - 1) // 2
        if self._is_min_level(i):
            if self._a[i] > self._a[parent]:
                self._a[i], self._a[parent] = self._a[parent], self._a[i]
                self._push_up_dir(parent, is_min=False)
            else:
                self._push_up_dir(i, is_min=True)
        else:
            if self._a[i] < self._a[parent]:
                self._a[i], self._a[parent] = self._a[parent], self._a[i]
                self._push_up_dir(parent, is_min=True)
            else:
                self._push_up_dir(i, is_min=False)

    def _push_up_dir(self, i: int, is_min: bool) -> None:
        while i >= 3:
            gp = ((i - 1) // 2 - 1) // 2
            if (is_min and self._a[i] < self._a[gp]) or ((not is_min) and self._a[i] > self._a[gp]):
                self._a[i], self._a[gp] = self._a[gp], self._a[i]
                i = gp
            else:
                break

    def _push_down(self, i: int) -> None:
        is_min = self._is_min_level(i)
        n = len(self._a)
        while True:
            left = 2 * i + 1
            if left >= n:
                break
            # Find extreme among children and grandchildren
            best = left
            best_is_gc = False
            right = left + 1
            if right < n and ((is_min and self._a[right] < self._a[best]) or ((not is_min) and self._a[right] > self._a[best])):
                best = right
            for gc in (2 * left + 1, 2 * left + 2, 2 * right + 1, 2 * right + 2):
                if gc < n and ((is_min and self._a[gc] < self._a[best]) or ((not is_min) and self._a[gc] > self._a[best])):
                    best = gc
                    best_is_gc = True
            if best_is_gc:
                if (is_min and self._a[best] < self._a[i]) or ((not is_min) and self._a[best] > self._a[i]):
                    self._a[i], self._a[best] = self._a[best], self._a[i]
                    parent = (best - 1) // 2
                    if (is_min and self._a[best] > self._a[parent]) or ((not is_min) and self._a[best] < self._a[parent]):
                        self._a[best], self._a[parent] = self._a[parent], self._a[best]
                    i = best
                else:
                    break
            else:
                if (is_min and self._a[best] < self._a[i]) or ((not is_min) and self._a[best] > self._a[i]):
                    self._a[i], self._a[best] = self._a[best], self._a[i]
                break

    def verify_invariants(self) -> None:
        """Explicit ValueError min-max heap property check across every node and descendant (safe under python3 -O)."""
        n = len(self._a)
        for i in range(n):
            is_min = self._is_min_level(i)
            stack = [2 * i + 1, 2 * i + 2]
            while stack:
                c = stack.pop()
                if c >= n:
                    continue
                if is_min and self._a[i] > self._a[c]:
                    raise ValueError(f"Min-level invariant violated at {i} vs {c}")
                if (not is_min) and self._a[i] < self._a[c]:
                    raise ValueError(f"Max-level invariant violated at {i} vs {c}")
                stack.append(2 * c + 1)
                stack.append(2 * c + 2)

    def __bool__(self) -> bool:
        return len(self) > 0

    def replace_min(self, item: T) -> T:
        old = self.pop_min()
        self.push(item)
        return old

    def replace_max(self, item: T) -> T:
        old = self.pop_max()
        self.push(item)
        return old
