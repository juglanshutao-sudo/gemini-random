#!/usr/bin/env python3
"""
P16: X-Fast Trie (Willard 1983) O(log log U) Integer Predecessor/Successor Engine
Batch: 20261231-gem-70s4 (gem70s4)
"""
import random
import time


class _Leaf:
    __slots__ = ("key", "prev", "next")
    def __init__(self, key: int):
        self.key = key
        self.prev = None
        self.next = None


class _Internal:
    __slots__ = ("left", "right", "desc_min", "desc_max")
    def __init__(self):
        self.left = None
        self.right = None
        self.desc_min = None
        self.desc_max = None


class XFastTrie:
    """Willard (1983) X-Fast Trie over integer universe [0, 2^bits - 1]."""
    def __init__(self, bits: int = 16):
        self.bits = bits
        self.universe = 1 << bits
        # levels[d] maps prefix (key >> (bits - d)) -> node at depth d (0=root, bits=leaf)
        self.levels = [{} for _ in range(bits + 1)]
        self.root = _Internal()
        self.levels[0][0] = self.root
        self.head = None
        self.tail = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def contains(self, x: int) -> bool:
        return 0 <= x < self.universe and x in self.levels[self.bits]

    def _lca_depth(self, x: int) -> int:
        lo, hi = 0, self.bits
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if (x >> (self.bits - mid)) in self.levels[mid]:
                lo = mid
            else:
                hi = mid - 1
        return lo

    def successor(self, x: int):
        if self._size == 0 or x >= self.tail.key:
            return None
        if x < self.head.key:
            return self.head.key
        if x in self.levels[self.bits]:
            nxt = self.levels[self.bits][x].next
            return nxt.key if nxt is not None else None
        d = self._lca_depth(x)
        node = self.levels[d][x >> (self.bits - d)]
        bit = (x >> (self.bits - 1 - d)) & 1
        leaf = node.desc_min if bit == 0 else node.desc_max
        while leaf is not None and leaf.key <= x:
            leaf = leaf.next
        return leaf.key if leaf is not None else None

    def predecessor(self, x: int):
        if self._size == 0 or x <= self.head.key:
            return None
        if x > self.tail.key:
            return self.tail.key
        if x in self.levels[self.bits]:
            prv = self.levels[self.bits][x].prev
            return prv.key if prv is not None else None
        d = self._lca_depth(x)
        node = self.levels[d][x >> (self.bits - d)]
        bit = (x >> (self.bits - 1 - d)) & 1
        leaf = node.desc_min if bit == 0 else node.desc_max
        while leaf is not None and leaf.key >= x:
            leaf = leaf.prev
        return leaf.key if leaf is not None else None

    def insert(self, x: int) -> bool:
        if not (0 <= x < self.universe):
            raise ValueError(f"Key {x} outside [0, {self.universe - 1}]")
        if x in self.levels[self.bits]:
            return False
        leaf = _Leaf(x)
        # Link into doubly-linked leaf list using predecessor
        if self._size == 0:
            self.head = self.tail = leaf
        else:
            pk = self.predecessor(x)
            if pk is None:
                leaf.next = self.head
                self.head.prev = leaf
                self.head = leaf
            else:
                pleaf = self.levels[self.bits][pk]
                nleaf = pleaf.next
                pleaf.next = leaf
                leaf.prev = pleaf
                leaf.next = nleaf
                if nleaf is not None:
                    nleaf.prev = leaf
                else:
                    self.tail = leaf

        # Walk top-down creating missing internal nodes & updating desc_min/desc_max
        cur = self.root
        for d in range(self.bits):
            bit = (x >> (self.bits - 1 - d)) & 1
            if cur.desc_min is None or x < cur.desc_min.key:
                cur.desc_min = leaf
            if cur.desc_max is None or x > cur.desc_max.key:
                cur.desc_max = leaf
            pref = x >> (self.bits - 1 - d)
            if d == self.bits - 1:
                if bit == 0: cur.left = leaf
                else: cur.right = leaf
                self.levels[self.bits][x] = leaf
            else:
                nxt = cur.left if bit == 0 else cur.right
                if nxt is None:
                    nxt = _Internal()
                    if bit == 0: cur.left = nxt
                    else: cur.right = nxt
                    self.levels[d + 1][pref] = nxt
                cur = nxt
        self._size += 1
        return True

    def delete(self, x: int) -> bool:
        if x not in self.levels[self.bits]:
            return False
        leaf = self.levels[self.bits].pop(x)
        # Unlink from doubly-linked leaf list
        if leaf.prev is not None: leaf.prev.next = leaf.next
        else: self.head = leaf.next
        if leaf.next is not None: leaf.next.prev = leaf.prev
        else: self.tail = leaf.prev
        self._size -= 1

        # Walk bottom-up pruning empty internal nodes and refreshing desc_min/desc_max
        for d in range(self.bits - 1, -1, -1):
            pref = x >> (self.bits - d)
            node = self.levels[d][pref]
            bit = (x >> (self.bits - 1 - d)) & 1
            child_pref = x >> (self.bits - 1 - d)
            if d == self.bits - 1:
                if bit == 0: node.left = None
                else: node.right = None
            else:
                if child_pref not in self.levels[d + 1]:
                    if bit == 0: node.left = None
                    else: node.right = None
            if node.left is None and node.right is None:
                node.desc_min = node.desc_max = None
                if d > 0:
                    del self.levels[d][pref]
            else:
                if d == self.bits - 1:
                    node.desc_min = node.left if node.left is not None else node.right
                    node.desc_max = node.right if node.right is not None else node.left
                else:
                    node.desc_min = node.left.desc_min if node.left is not None else node.right.desc_min
                    node.desc_max = node.right.desc_max if node.right is not None else node.left.desc_max
        return True


def self_test() -> int:
    rng = random.Random(7042)
    trie = XFastTrie(bits=12)  # U = 4096
    ref = set()
    for _ in range(3000):
        op = rng.random()
        x = rng.randrange(4096)
        if op < 0.45:
            assert trie.insert(x) == (x not in ref)
            ref.add(x)
        elif op < 0.70:
            assert trie.delete(x) == (x in ref)
            ref.discard(x)
        else:
            assert trie.contains(x) == (x in ref)
            exp_succ = min((v for v in ref if v > x), default=None)
            exp_pred = max((v for v in ref if v < x), default=None)
            assert trie.successor(x) == exp_succ, f"succ({x}): {trie.successor(x)} != {exp_succ}"
            assert trie.predecessor(x) == exp_pred, f"pred({x}): {trie.predecessor(x)} != {exp_pred}"
    assert len(trie) == len(ref)

    t0 = time.perf_counter()
    big = XFastTrie(bits=16)
    keys = rng.sample(range(65536), 2000)
    for k in keys:
        big.insert(k)
    t_ins = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    hits = sum(1 for q in range(0, 65536, 32) if big.successor(q) is not None)
    t_qry = (time.perf_counter() - t1) * 1000.0
    print(f"XFAST SELF-TEST PASS: fuzz=3000 steps, final_size={len(trie)}, ins_2000_ms={t_ins:.2f}, qry_2048_ms={t_qry:.2f}, hits={hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
