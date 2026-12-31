import math
import random


def _validate_key(key):
    if isinstance(key, bool):
        raise TypeError("boolean keys are not supported (collides with int)")
    if isinstance(key, float) and math.isnan(key):
        raise ValueError("NaN keys are not supported")


class _Node:
    __slots__ = ("key", "val", "forward")

    def __init__(self, key, val, level):
        self.key = key
        self.val = val
        self.forward = [None] * (level + 1)


class SkipListMap:
    def __init__(self, max_level=16, p=0.5, seed=0):
        if isinstance(seed, bool):
            raise TypeError("seed must not be bool")
        self.max_level = max_level
        self.p = p
        self.rng = random.Random(seed)
        self.head = _Node(None, None, max_level)
        self.level = 0
        self._size = 0

    def __len__(self):
        return self._size

    def _random_level(self):
        lvl = 0
        while lvl < self.max_level and self.rng.random() < self.p:
            lvl += 1
        return lvl

    def put(self, key, val):
        _validate_key(key)
        update = [None] * (self.max_level + 1)
        curr = self.head
        for i in range(self.level, -1, -1):
            while curr.forward[i] is not None and curr.forward[i].key < key:
                curr = curr.forward[i]
            update[i] = curr
        nxt = curr.forward[0]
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

    def get(self, key, default=None):
        _validate_key(key)
        curr = self.head
        for i in range(self.level, -1, -1):
            while curr.forward[i] is not None and curr.forward[i].key < key:
                curr = curr.forward[i]
        nxt = curr.forward[0]
        return nxt.val if nxt is not None and nxt.key == key else default

    def delete(self, key):
        _validate_key(key)
        update = [None] * (self.max_level + 1)
        curr = self.head
        for i in range(self.level, -1, -1):
            while curr.forward[i] is not None and curr.forward[i].key < key:
                curr = curr.forward[i]
            update[i] = curr
        target = curr.forward[0]
        if target is None or target.key != key:
            return False
        for i in range(self.level + 1):
            if update[i].forward[i] != target:
                break
            update[i].forward[i] = target.forward[i]
        while self.level > 0 and self.head.forward[self.level] is None:
            self.level -= 1
        self._size -= 1
        return True

    def floor(self, key):
        """Return (k, v) with largest k <= key, or None."""
        _validate_key(key)
        curr = self.head
        for i in range(self.level, -1, -1):
            while curr.forward[i] is not None and curr.forward[i].key <= key:
                curr = curr.forward[i]
        return (curr.key, curr.val) if curr is not self.head else None

    def ceiling(self, key):
        """Return (k, v) with smallest k >= key, or None."""
        _validate_key(key)
        curr = self.head
        for i in range(self.level, -1, -1):
            while curr.forward[i] is not None and curr.forward[i].key < key:
                curr = curr.forward[i]
        nxt = curr.forward[0]
        return (nxt.key, nxt.val) if nxt is not None else None

    def range_items(self, lo, hi):
        _validate_key(lo)
        _validate_key(hi)
        out = []
        curr = self.head
        for i in range(self.level, -1, -1):
            while curr.forward[i] is not None and curr.forward[i].key < lo:
                curr = curr.forward[i]
        curr = curr.forward[0]
        while curr is not None and curr.key <= hi:
            out.append((curr.key, curr.val))
            curr = curr.forward[0]
        return out
