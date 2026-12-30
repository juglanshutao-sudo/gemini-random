#!/usr/bin/env python3
"""Strict O(1) LFU Cache Engine for get, put, and delete (Shah, Mitra & Matani 2010)."""
import argparse, random

class _ItemNode:
    __slots__ = ("key", "val", "bucket", "prev", "next")
    def __init__(self, key=None, val=None, bucket=None):
        self.key = key
        self.val = val
        self.bucket = bucket
        self.prev = None
        self.next = None

class _FreqBucket:
    """Doubly-linked frequency bucket node containing a doubly-linked LRU item list."""
    __slots__ = ("freq", "prev", "next", "head", "tail", "size")
    def __init__(self, freq: int = 0):
        self.freq = freq
        self.prev = None
        self.next = None
        self.head = _ItemNode()
        self.tail = _ItemNode()
        self.head.next = self.tail
        self.tail.prev = self.head
        self.size = 0

    def push_front(self, node: _ItemNode):
        nxt = self.head.next
        node.prev = self.head
        node.next = nxt
        node.bucket = self
        self.head.next = node
        nxt.prev = node
        self.size += 1

    def remove(self, node: _ItemNode):
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = None
        node.next = None
        node.bucket = None
        self.size -= 1

    def pop_back(self):
        if self.size == 0:
            return None
        node = self.tail.prev
        self.remove(node)
        return node

class LFUCache:
    """True O(1) get(), put(), and delete() via a doubly-linked list of frequency buckets."""
    def __init__(self, capacity: int):
        if capacity < 0:
            raise ValueError("capacity must be >= 0")
        self.capacity = capacity
        self.nodes = {}
        # Sentinel doubly-linked frequency list (ascending freq from head.next to tail.prev)
        self.f_head = _FreqBucket(0)
        self.f_tail = _FreqBucket(0)
        self.f_head.next = self.f_tail
        self.f_tail.prev = self.f_head
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def __len__(self) -> int:
        return len(self.nodes)

    @property
    def min_freq(self) -> int:
        return 0 if self.f_head.next is self.f_tail else self.f_head.next.freq

    def _insert_bucket_after(self, prev_b: _FreqBucket, freq: int) -> _FreqBucket:
        b = _FreqBucket(freq)
        nxt = prev_b.next
        b.prev = prev_b
        b.next = nxt
        prev_b.next = b
        nxt.prev = b
        return b

    def _remove_bucket(self, b: _FreqBucket):
        b.prev.next = b.next
        b.next.prev = b.prev
        b.prev = None
        b.next = None

    def _touch(self, node: _ItemNode):
        old_b = node.bucket
        nxt_f = old_b.freq + 1
        if old_b.next is not self.f_tail and old_b.next.freq == nxt_f:
            new_b = old_b.next
        else:
            new_b = self._insert_bucket_after(old_b, nxt_f)
        old_b.remove(node)
        new_b.push_front(node)
        if old_b.size == 0:
            self._remove_bucket(old_b)

    def get(self, key, default=None):
        node = self.nodes.get(key)
        if node is None:
            self.misses += 1
            return default
        self.hits += 1
        self._touch(node)
        return node.val

    def put(self, key, value):
        if self.capacity == 0:
            return None
        if key in self.nodes:
            node = self.nodes[key]
            node.val = value
            self._touch(node)
            return None
        evicted_key = None
        if len(self.nodes) >= self.capacity:
            min_b = self.f_head.next
            victim = min_b.pop_back()
            if min_b.size == 0:
                self._remove_bucket(min_b)
            del self.nodes[victim.key]
            evicted_key = victim.key
            self.evictions += 1
        if self.f_head.next is not self.f_tail and self.f_head.next.freq == 1:
            b1 = self.f_head.next
        else:
            b1 = self._insert_bucket_after(self.f_head, 1)
        node = _ItemNode(key, value, b1)
        self.nodes[key] = node
        b1.push_front(node)
        return evicted_key

    def delete(self, key) -> bool:
        """Strictly O(1) deletion including when removing the sole item in min_freq."""
        node = self.nodes.pop(key, None)
        if node is None:
            return False
        b = node.bucket
        b.remove(node)
        if b.size == 0:
            self._remove_bucket(b)
        return True

    def check_invariants(self):
        total = 0
        prev_b = self.f_head
        cur_b = self.f_head.next
        last_freq = 0
        while cur_b is not self.f_tail:
            assert cur_b.prev is prev_b, "Broken bucket prev pointer"
            assert cur_b.freq > last_freq, "Non-increasing bucket frequencies"
            assert cur_b.size > 0, f"Empty bucket {cur_b.freq}"
            last_freq = cur_b.freq
            prev_n = cur_b.head
            cur_n = cur_b.head.next
            cnt = 0
            while cur_n is not cur_b.tail:
                assert cur_n.prev is prev_n, "Broken item prev pointer"
                assert cur_n.bucket is cur_b
                assert self.nodes[cur_n.key] is cur_n
                prev_n = cur_n
                cur_n = cur_n.next
                cnt += 1
            assert cur_b.tail.prev is prev_n, "Broken tail.prev pointer"
            assert cnt == cur_b.size
            total += cnt
            prev_b = cur_b
            cur_b = cur_b.next
        assert self.f_tail.prev is prev_b, "Broken f_tail.prev pointer"
        assert total == len(self.nodes) <= self.capacity

class _ReferenceLFU:
    def __init__(self, cap):
        self.cap = cap
        self.store = {}
        self.tick = 0
    def get(self, k, default=None):
        if k not in self.store: return default
        self.tick += 1; self.store[k][1] += 1; self.store[k][2] = self.tick
        return self.store[k][0]
    def put(self, k, v):
        if self.cap == 0: return None
        self.tick += 1
        if k in self.store:
            self.store[k][0] = v; self.store[k][1] += 1; self.store[k][2] = self.tick
            return None
        ev = None
        if len(self.store) >= self.cap:
            ev = min(self.store.items(), key=lambda kv: (kv[1][1], kv[1][2]))[0]
            del self.store[ev]
        self.store[k] = [v, 1, self.tick]
        return ev
    def delete(self, k):
        return self.store.pop(k, None) is not None

def self_test():
    c0 = LFUCache(0)
    assert c0.put("a", 1) is None and c0.get("a") is None and len(c0) == 0 and c0.misses == 1
    c0.check_invariants()

    c = LFUCache(2)
    c.put(1, "a"); c.put(2, "b")
    assert c.get(1) == "a" and c.hits == 1
    assert c.put(3, "c") == 2 and c.evictions == 1
    assert c.get(2) is None and c.misses == 1
    assert c.delete(3) is True and c.min_freq == 2  # O(1) bucket removal
    assert c.delete(1) is True and c.min_freq == 0
    c.check_invariants()

    rng = random.Random(20261230)
    for cap in (1, 3, 8, 25):
        fast = LFUCache(cap)
        ref = _ReferenceLFU(cap)
        keys = [f"k{i}" for i in range(cap * 3)]
        for step in range(500):
            op = rng.random()
            k = rng.choice(keys)
            if op < 0.45:
                assert fast.get(k) == ref.get(k)
            elif op < 0.88:
                assert fast.put(k, step) == ref.put(k, step)
            else:
                assert fast.delete(k) == ref.delete(k)
            if step % 25 == 0:
                fast.check_invariants()
        fast.check_invariants()
    print("[PASS] lfu_cache V3 self-test passed (strict O(1) get/put/delete + prev-pointer invariants + 2,000-op fuzzing)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Strict O(1) LFU Eviction Cache Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        print("Use --self-test to run built-in verification.")
