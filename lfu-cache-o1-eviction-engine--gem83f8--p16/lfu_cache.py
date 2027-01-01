#!/usr/bin/env python3
"""
P16: O(1) LFU Cache Engine (Shah, Mitra & Matani 2010 Doubly-Linked Frequency Buckets)
Batch: 20270101-gem-83f8 (gem83f8)
"""
import random
import time


class _Node:
    __slots__ = ("key", "val", "freq", "prev", "next")

    def __init__(self, key, val):
        self.key = key
        self.val = val
        self.freq = 1
        self.prev = None
        self.next = None


class _DList:
    __slots__ = ("head", "tail", "size")

    def __init__(self):
        self.head = _Node(None, None)
        self.tail = _Node(None, None)
        self.head.next = self.tail
        self.tail.prev = self.head
        self.size = 0

    def push_front(self, node: _Node):
        nxt = self.head.next
        node.prev = self.head
        node.next = nxt
        self.head.next = node
        nxt.prev = node
        self.size += 1

    def remove(self, node: _Node):
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None
        self.size -= 1

    def pop_back(self) -> _Node:
        node = self.tail.prev
        self.remove(node)
        return node


class LFUCache:
    """Strict O(1) get/put LFU cache with LRU tie-breaking within the same frequency."""

    def __init__(self, capacity: int):
        if capacity < 0:
            raise ValueError("capacity must be non-negative")
        self.cap = capacity
        self.nodes = {}
        self.buckets = {}
        self.min_freq = 0

    def __len__(self) -> int:
        return len(self.nodes)

    def _touch(self, node: _Node):
        old_f = node.freq
        b = self.buckets[old_f]
        b.remove(node)
        if b.size == 0:
            del self.buckets[old_f]
            if self.min_freq == old_f:
                self.min_freq += 1
        node.freq = old_f + 1
        if node.freq not in self.buckets:
            self.buckets[node.freq] = _DList()
        self.buckets[node.freq].push_front(node)

    def get(self, key):
        node = self.nodes.get(key)
        if node is None:
            return None
        self._touch(node)
        return node.val

    def put(self, key, val):
        if self.cap == 0:
            return
        if key in self.nodes:
            node = self.nodes[key]
            node.val = val
            self._touch(node)
            return
        if len(self.nodes) >= self.cap:
            evict_b = self.buckets[self.min_freq]
            victim = evict_b.pop_back()
            if evict_b.size == 0:
                del self.buckets[self.min_freq]
            del self.nodes[victim.key]
        node = _Node(key, val)
        self.nodes[key] = node
        if 1 not in self.buckets:
            self.buckets[1] = _DList()
        self.buckets[1].push_front(node)
        self.min_freq = 1


def self_test():
    # Differential fuzz test against O(N) reference oracle
    rng = random.Random(83016)
    cap = 16
    cache = LFUCache(cap)
    oracle = {}  # key -> [val, freq, last_tick]
    for tick in range(3000):
        k = rng.randrange(40)
        if rng.random() < 0.55:
            got = cache.get(k)
            if k in oracle:
                oracle[k][1] += 1
                oracle[k][2] = tick
                exp = oracle[k][0]
            else:
                exp = None
            assert got == exp, f"get mismatch at tick {tick}: got={got}, exp={exp}"
        else:
            v = rng.randrange(10000)
            cache.put(k, v)
            if k in oracle:
                oracle[k][0] = v
                oracle[k][1] += 1
                oracle[k][2] = tick
            else:
                if len(oracle) >= cap:
                    victim = min(oracle, key=lambda x: (oracle[x][1], oracle[x][2]))
                    del oracle[victim]
                oracle[k] = [v, 1, tick]
        assert len(cache) == len(oracle)

    # Zero-capacity edge case
    z = LFUCache(0)
    z.put("a", 1)
    assert z.get("a") is None and len(z) == 0

    # Microbenchmark: 10,000 mixed ops
    c2 = LFUCache(256)
    t0 = time.perf_counter()
    for i in range(10000):
        k = (i * 37) % 512
        if i & 1:
            c2.get(k)
        else:
            c2.put(k, i)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(f"LFU CACHE SELF-TEST PASS: fuzz=3000 steps, cap0=OK, ops_10k_ms={dt_ms:.2f}")


if __name__ == "__main__":
    self_test()
