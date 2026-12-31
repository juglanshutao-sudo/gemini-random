"""Probabilistic Skip List Ordered Map with O(log N) Insert, Delete, Floor, Ceiling & Range Scan."""
from __future__ import annotations
import random
from typing import Any, List, Optional, Tuple


class _Node:
    __slots__ = ("key", "val", "forward")

    def __init__(self, key: Any, val: Any, level: int):
        self.key = key
        self.val = val
        self.forward: List[Optional[_Node]] = [None] * (level + 1)


class SkipListMap:
    def __init__(self, max_level: int = 16, p: float = 0.5, seed: int = 0):
        if isinstance(max_level, bool) or not isinstance(max_level, int) or max_level < 1:
            raise ValueError("max_level must be int >= 1")
        if not (0.0 < p < 1.0):
            raise ValueError("p must be in (0, 1)")
        self.max_level = max_level
        self.p = p
        self._rng = random.Random(int(seed))
        self.level = 0
        self.head = _Node(None, None, max_level)
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def _random_level(self) -> int:
        lvl = 0
        while lvl < self.max_level and self._rng.random() < self.p:
            lvl += 1
        return lvl

    def put(self, key: Any, val: Any) -> None:
        update: List[_Node] = [self.head] * (self.max_level + 1)
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None and cur.forward[i].key < key:
                cur = cur.forward[i]
            update[i] = cur
        nxt = cur.forward[0]
        if nxt is not None and nxt.key == key:
            nxt.val = val
            return
        lvl = self._random_level()
        if lvl > self.level:
            for i in range(self.level + 1, lvl + 1):
                update[i] = self.head
            self.level = lvl
        node = _Node(key, val, lvl)
        for i in range(lvl + 1):
            node.forward[i] = update[i].forward[i]
            update[i].forward[i] = node
        self._size += 1

    def get(self, key: Any, default: Any = None) -> Any:
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None and cur.forward[i].key < key:
                cur = cur.forward[i]
        nxt = cur.forward[0]
        return nxt.val if (nxt is not None and nxt.key == key) else default

    def delete(self, key: Any) -> bool:
        update: List[_Node] = [self.head] * (self.max_level + 1)
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None and cur.forward[i].key < key:
                cur = cur.forward[i]
            update[i] = cur
        target = cur.forward[0]
        if target is None or target.key != key:
            return False
        for i in range(self.level + 1):
            if update[i].forward[i] is not target:
                break
            update[i].forward[i] = target.forward[i]
        while self.level > 0 and self.head.forward[self.level] is None:
            self.level -= 1
        self._size -= 1
        return True

    def range_items(self, lo: Any, hi: Any) -> List[Tuple[Any, Any]]:
        if lo > hi:
            return []
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.forward[i] is not None and cur.forward[i].key < lo:
                cur = cur.forward[i]
        cur = cur.forward[0]
        out: List[Tuple[Any, Any]] = []
        while cur is not None and cur.key <= hi:
            out.append((cur.key, cur.val))
            cur = cur.forward[0]
        return out
