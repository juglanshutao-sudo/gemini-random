"""O(1) LFU Cache using frequency-bucket doubly-linked lists (Shah-Mitra-Matani 2010)."""

from __future__ import annotations


class _Node:
    __slots__ = ("key", "val", "freq", "prev", "next")

    def __init__(self, key=None, val=None, freq: int = 1):
        self.key = key
        self.val = val
        self.freq = freq
        self.prev: _Node | None = None
        self.next: _Node | None = None


class _DList:
    def __init__(self) -> None:
        self.head = _Node()
        self.tail = _Node()
        self.head.next = self.tail
        self.tail.prev = self.head
        self.size = 0

    def add_front(self, node: _Node) -> None:
        nxt = self.head.next
        node.prev = self.head
        node.next = nxt
        self.head.next = node
        nxt.prev = node
        self.size += 1

    def remove(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev
        self.size -= 1

    def pop_back(self) -> _Node:
        node = self.tail.prev
        self.remove(node)
        return node


class LFUCache:
    def __init__(self, capacity: int) -> None:
        self.capacity = max(0, capacity)
        self.nodes: dict = {}
        self.buckets: dict[int, _DList] = {}
        self.min_freq = 0

    def _touch(self, node: _Node) -> None:
        f = node.freq
        self.buckets[f].remove(node)
        if self.buckets[f].size == 0:
            del self.buckets[f]
            if self.min_freq == f:
                self.min_freq += 1
        node.freq = f + 1
        self.buckets.setdefault(node.freq, _DList()).add_front(node)

    def get(self, key):
        node = self.nodes.get(key)
        if node is None:
            return None
        self._touch(node)
        return node.val

    def put(self, key, val) -> None:
        if self.capacity == 0:
            return
        if key in self.nodes:
            node = self.nodes[key]
            node.val = val
            self._touch(node)
            return
        if len(self.nodes) >= self.capacity:
            evict = self.buckets[self.min_freq].pop_back()
            del self.nodes[evict.key]
            if self.buckets[self.min_freq].size == 0:
                del self.buckets[self.min_freq]
        node = _Node(key, val, freq=1)
        self.nodes[key] = node
        self.buckets.setdefault(1, _DList()).add_front(node)
        self.min_freq = 1
