#!/usr/bin/env python3
"""
P16: Hollow Heap (Hansen, Kaplan, Tarjan & Zwick, 2015) Priority Queue Engine
Supports O(1) amortized insert, find_min, meld, decrease_key, and O(log n) amortized delete_min.
Batch: 20270101-gem-89l4 (gem89l4)
"""
import random
import time


class _Item:
    __slots__ = ("value", "node", "alive")

    def __init__(self, value, node):
        self.value = value
        self.node = node
        self.alive = True


class _Node:
    __slots__ = ("key", "item", "child", "next", "ep", "rank")

    def __init__(self, key, item):
        self.key = key
        self.item = item
        self.child = None
        self.next = None
        self.ep = None
        self.rank = 0


class HollowHeap:
    """Two-parent Hollow Heap with lazy deletion and O(1) decrease_key."""

    def __init__(self):
        self.root = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def _add_child(self, v: _Node, w: _Node):
        v.next = w.child
        w.child = v

    def _link(self, v: _Node, w: _Node) -> _Node:
        if v.key >= w.key:
            self._add_child(v, w)
            return w
        self._add_child(w, v)
        return v

    def _meld_roots(self, h1, h2):
        if h1 is None:
            return h2
        if h2 is None:
            return h1
        return self._link(h1, h2)

    def meld(self, other: "HollowHeap"):
        if other is self or other.root is None:
            return
        self.root = self._meld_roots(self.root, other.root)
        self._size += other._size
        other.root = None
        other._size = 0

    def insert(self, key, value):
        node = _Node(key, None)
        item = _Item(value, node)
        node.item = item
        self.root = self._meld_roots(self.root, node)
        self._size += 1
        return item

    def find_min(self):
        if self.root is None:
            raise IndexError("find_min from empty HollowHeap")
        return self.root.key, self.root.item.value

    def decrease_key(self, item: _Item, new_key):
        if not item.alive:
            raise ValueError("Item already deleted")
        u = item.node
        if new_key >= u.key:
            return
        if u is self.root:
            u.key = new_key
            return
        v = _Node(new_key, item)
        u.item = None  # u becomes hollow
        item.node = v
        if u.rank > 2:
            v.rank = u.rank - 2
        v.child = u
        u.ep = v
        self.root = self._link(v, self.root)

    def delete_min(self):
        if self.root is None:
            raise IndexError("delete_min from empty HollowHeap")
        min_key = self.root.key
        min_item = self.root.item
        min_item.alive = False
        min_val = min_item.value
        self.root.item = None
        self._size -= 1

        # Destroy hollow roots and link full roots by rank
        A = {}
        max_rank = 0
        h = self.root
        h.next = None
        while h is not None:
            u = h
            h = h.next
            u.next = None
            w = u.child
            while w is not None:
                v = w
                w = w.next
                if v.item is None:
                    # Hollow child
                    if v.ep is None:
                        v.next = h
                        h = v
                    else:
                        if v.ep is u:
                            w = None
                        else:
                            v.next = None
                        v.ep = None
                else:
                    v.next = None
                    # Full root -> ranked link
                    while v.rank in A:
                        other = A.pop(v.rank)
                        v = self._link(v, other)
                        v.rank += 1
                    A[v.rank] = v
                    if v.rank > max_rank:
                        max_rank = v.rank

        new_root = None
        for r in range(max_rank + 1):
            if r in A:
                node = A[r]
                node.next = None
                new_root = self._meld_roots(new_root, node)
        self.root = new_root
        return min_key, min_val


def self_test():
    rng = random.Random(89016)
    hh = HollowHeap()
    ref = {}  # id -> key
    handles = {}
    nxt = 0
    for _ in range(3000):
        op = rng.random()
        if op < 0.45 or not ref:
            k = rng.randint(1, 50000)
            h = hh.insert(k, nxt)
            ref[nxt] = k
            handles[nxt] = h
            nxt += 1
        elif op < 0.78 and ref:
            uid = rng.choice(list(ref.keys()))
            if ref[uid] > 1:
                nk = rng.randint(0, ref[uid] - 1)
                hh.decrease_key(handles[uid], nk)
                ref[uid] = nk
        else:
            mk, mv = hh.delete_min()
            exp_k = min(ref.values())
            assert mk == exp_k and ref[mv] == mk, f"Mismatch got ({mk},{mv}) exp_k={exp_k}"
            del ref[mv]
            del handles[mv]
        assert len(hh) == len(ref)
        if ref:
            fk, fv = hh.find_min()
            assert fk == min(ref.values()) and ref[fv] == fk
    # Drain remaining
    while ref:
        mk, mv = hh.delete_min()
        assert mk == min(ref.values()) and ref[mv] == mk
        del ref[mv]

    # Micro-benchmark: 2,000 inserts + 2,000 decrease-keys + 2,000 delete-mins
    t0 = time.perf_counter()
    hh2 = HollowHeap()
    hs = [hh2.insert(rng.randint(10000, 99999), i) for i in range(2000)]
    for i in range(2000):
        hh2.decrease_key(hs[i], rng.randint(0, 9999))
    for _ in range(2000):
        hh2.delete_min()
    ms = (time.perf_counter() - t0) * 1000.0
    # Edge-case & meld assertions
    empty = HollowHeap()
    for fn in (empty.find_min, empty.delete_min):
        try:
            fn()
            raise AssertionError("Expected IndexError on empty HollowHeap")
        except IndexError:
            pass
    ha, hb = HollowHeap(), HollowHeap()
    ia = ha.insert(10, "a")
    hb.insert(5, "b")
    ha.meld(hb)
    assert len(ha) == 2 and len(hb) == 0 and ha.find_min() == (5, "b")
    ha.decrease_key(ia, 20)  # no-op when new_key >= current key
    assert ha.delete_min() == (5, "b") and ha.delete_min() == (10, "a")
    try:
        ha.decrease_key(ia, 1)
        raise AssertionError("Expected ValueError on deleted item")
    except ValueError:
        pass
    print(f"HOLLOW HEAP SELF-TEST PASS: fuzz=3000 steps, meld+edge=OK, bench_6000_ops_ms={ms:.2f}")


if __name__ == "__main__":
    self_test()
