#!/usr/bin/env python3
"""
P16: HAMT (Hash Array Mapped Trie) Persistent Immutable Dictionary Engine
Batch: 20270102-gem-110h7 (gem110h7)
Bagwell (2001) 32-way bitmap-compressed persistent hash trie with structural sharing.
"""
import argparse
import hashlib
import random
import sys
import time

BITS = 5
MASK = (1 << BITS) - 1


def _hash32(key) -> int:
    return int.from_bytes(hashlib.blake2b(repr(key).encode("utf-8"), digest_size=4).digest(), "little")


def _popcount(x: int) -> int:
    return x.bit_count()


class _Leaf:
    __slots__ = ("h", "entries")
    def __init__(self, h: int, entries: tuple):
        self.h = h
        self.entries = entries  # tuple of (k, v) pairs sharing hash h


class _Node:
    __slots__ = ("bitmap", "children")
    def __init__(self, bitmap: int = 0, children: tuple = ()):
        self.bitmap = bitmap
        self.children = children


class HAMT:
    """Immutable persistent hash array mapped trie."""
    __slots__ = ("_root", "_size")

    def __init__(self, root=None, size: int = 0):
        self._root = root
        self._size = size

    def __len__(self) -> int:
        return self._size

    def get(self, key, default=None):
        h = _hash32(key)
        node = self._root
        shift = 0
        while node is not None:
            if isinstance(node, _Leaf):
                if node.h == h:
                    for k, v in node.entries:
                        if k == key:
                            return v
                return default
            bit = 1 << ((h >> shift) & MASK)
            if not (node.bitmap & bit):
                return default
            idx = _popcount(node.bitmap & (bit - 1))
            node = node.children[idx]
            shift += BITS
        return default

    def assoc(self, key, value) -> "HAMT":
        h = _hash32(key)
        new_root, added = self._assoc(self._root, h, key, value, 0)
        return HAMT(new_root, self._size + (1 if added else 0))

    @classmethod
    def _assoc(cls, node, h: int, key, value, shift: int):
        if node is None:
            return _Leaf(h, ((key, value),)), True
        if isinstance(node, _Leaf):
            if node.h == h:
                for i, (k, _) in enumerate(node.entries):
                    if k == key:
                        new_e = node.entries[:i] + ((key, value),) + node.entries[i + 1:]
                        return _Leaf(h, new_e), False
                return _Leaf(h, node.entries + ((key, value),)), True
            # Split leaf into internal node
            b1 = 1 << ((node.h >> shift) & MASK)
            new_node = _Node(b1, (node,))
            return cls._assoc(new_node, h, key, value, shift)
        bit = 1 << ((h >> shift) & MASK)
        idx = _popcount(node.bitmap & (bit - 1))
        if node.bitmap & bit:
            new_child, added = cls._assoc(node.children[idx], h, key, value, shift + BITS)
            new_children = node.children[:idx] + (new_child,) + node.children[idx + 1:]
            return _Node(node.bitmap, new_children), added
        new_child = _Leaf(h, ((key, value),))
        new_children = node.children[:idx] + (new_child,) + node.children[idx:]
        return _Node(node.bitmap | bit, new_children), True

    def dissoc(self, key) -> "HAMT":
        h = _hash32(key)
        new_root, removed = self._dissoc(self._root, h, key, 0)
        if not removed:
            return self
        return HAMT(new_root, self._size - 1)

    @classmethod
    def _dissoc(cls, node, h: int, key, shift: int):
        if node is None:
            return None, False
        if isinstance(node, _Leaf):
            if node.h != h:
                return node, False
            for i, (k, _) in enumerate(node.entries):
                if k == key:
                    rem = node.entries[:i] + node.entries[i + 1:]
                    return (_Leaf(h, rem) if rem else None), True
            return node, False
        bit = 1 << ((h >> shift) & MASK)
        if not (node.bitmap & bit):
            return node, False
        idx = _popcount(node.bitmap & (bit - 1))
        new_child, removed = cls._dissoc(node.children[idx], h, key, shift + BITS)
        if not removed:
            return node, False
        if new_child is None:
            new_bm = node.bitmap & ~bit
            if new_bm == 0:
                return None, True
            new_ch = node.children[:idx] + node.children[idx + 1:]
            if len(new_ch) == 1 and isinstance(new_ch[0], _Leaf):
                return new_ch[0], True
            return _Node(new_bm, new_ch), True
        new_ch = node.children[:idx] + (new_child,) + node.children[idx + 1:]
        return _Node(node.bitmap, new_ch), True


def self_test() -> int:
    rng = random.Random(20270102)
    m = HAMT()
    ref = {}
    snapshots = []
    for step in range(3000):
        op = rng.random()
        k = f"k_{rng.randrange(400)}"
        if op < 0.60:
            v = rng.randrange(100000)
            m = m.assoc(k, v)
            ref[k] = v
        elif op < 0.85:
            m = m.dissoc(k)
            ref.pop(k, None)
        else:
            assert m.get(k) == ref.get(k)
        assert len(m) == len(ref)
        if step % 300 == 0:
            snapshots.append((m, dict(ref)))
    # Verify immutability of all historical snapshots
    for snap_m, snap_ref in snapshots:
        assert len(snap_m) == len(snap_ref)
        for k, v in snap_ref.items():
            assert snap_m.get(k) == v
    # Micro-benchmark: 2,000 persistent inserts + 2,000 lookups
    t0 = time.perf_counter()
    bm = HAMT()
    for i in range(2000):
        bm = bm.assoc(f"item_{i}", i)
    t_ins = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    for i in range(2000):
        assert bm.get(f"item_{i}") == i
    t_get = (time.perf_counter() - t1) * 1000.0
    print(f"HAMT SELF-TEST PASS: fuzz=3000 steps, snapshots={len(snapshots)}, insert_2000_ms={t_ins:.2f}, get_2000_ms={t_get:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="HAMT Persistent Hash Trie Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test())
