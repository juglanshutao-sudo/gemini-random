#!/usr/bin/env python3
"""
P16: Crit-Bit Tree (D. J. Bernstein Compressed Binary Prefix Tree) Engine
Batch: 20261231-gem-60f3 (gem60f3) — V3 Hardened
"""
import random
import time


class _Internal:
    __slots__ = ("byte_idx", "other_bits", "child")

    def __init__(self, byte_idx: int, other_bits: int, left, right):
        self.byte_idx = byte_idx
        self.other_bits = other_bits
        self.child = [left, right]


class CritBitTree:
    """Exact lexicographically ordered NUL-free byte/UTF-8 string set (D. J. Bernstein C-string semantics)
    with O(|key|) lookup, insert, delete, and prefix scan."""

    def __init__(self):
        self._root = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _to_bytes(key) -> bytes:
        b = key.encode("utf-8") if isinstance(key, str) else bytes(key)
        if b"\x00" in b:
            raise ValueError("Crit-bit keys must not contain NUL (\\x00) bytes (C-string terminator semantics)")
        return b

    @staticmethod
    def _direction(node: _Internal, key: bytes) -> int:
        c = key[node.byte_idx] if node.byte_idx < len(key) else 0
        return (1 + (node.other_bits | c)) >> 8

    def contains(self, key) -> bool:
        if self._root is None:
            return False
        k = self._to_bytes(key)
        p = self._root
        while isinstance(p, _Internal):
            p = p.child[self._direction(p, k)]
        return p == k

    def insert(self, key) -> bool:
        k = self._to_bytes(key)
        if self._root is None:
            self._root = k
            self._size = 1
            return True
        p = self._root
        while isinstance(p, _Internal):
            p = p.child[self._direction(p, k)]
        if p == k:
            return False
        # Find first differing byte
        max_len = max(len(k), len(p))
        byte_idx = 0
        diff = 0
        for byte_idx in range(max_len):
            bk = k[byte_idx] if byte_idx < len(k) else 0
            bp = p[byte_idx] if byte_idx < len(p) else 0
            if bk != bp:
                diff = bk ^ bp
                break
        # Highest differing bit -> other_bits mask (all 1s except highest diff bit = 0)
        high_bit = 1 << (diff.bit_length() - 1)
        other_bits = (~high_bit) & 0xFF
        new_dir = (1 + (other_bits | (p[byte_idx] if byte_idx < len(p) else 0))) >> 8
        # Walk from root to insert maintaining (byte_idx, other_bits) order
        parent = None
        parent_dir = 0
        cur = self._root
        while isinstance(cur, _Internal):
            if cur.byte_idx > byte_idx:
                break
            if cur.byte_idx == byte_idx and cur.other_bits > other_bits:
                break
            d = self._direction(cur, k)
            parent = cur
            parent_dir = d
            cur = cur.child[d]
        if new_dir == 0:
            node = _Internal(byte_idx, other_bits, cur, k)
        else:
            node = _Internal(byte_idx, other_bits, k, cur)
        if parent is None:
            self._root = node
        else:
            parent.child[parent_dir] = node
        self._size += 1
        return True

    def delete(self, key) -> bool:
        if self._root is None:
            return False
        k = self._to_bytes(key)
        grandparent = None
        gp_dir = 0
        parent = None
        p_dir = 0
        cur = self._root
        while isinstance(cur, _Internal):
            grandparent, gp_dir = parent, p_dir
            d = self._direction(cur, k)
            parent, p_dir = cur, d
            cur = cur.child[d]
        if cur != k:
            return False
        if parent is None:
            self._root = None
        else:
            sibling = parent.child[1 - p_dir]
            if grandparent is None:
                self._root = sibling
            else:
                grandparent.child[gp_dir] = sibling
        self._size -= 1
        return True

    def _collect(self, node, out):
        if node is None:
            return
        if isinstance(node, _Internal):
            self._collect(node.child[0], out)
            self._collect(node.child[1], out)
        else:
            out.append(node)

    def prefix_keys(self, prefix) -> list:
        if self._root is None:
            return []
        pref = self._to_bytes(prefix)
        p = self._root
        top = self._root
        while isinstance(p, _Internal):
            d = self._direction(p, pref)
            if p.byte_idx < len(pref):
                top = p.child[d]
            p = p.child[d]
        if not p.startswith(pref):
            return []
        out = []
        self._collect(top, out)
        return out

    def ordered_keys(self) -> list:
        out = []
        self._collect(self._root, out)
        return out


def self_test() -> int:
    rng = random.Random(6016)
    tree = CritBitTree()
    ref = set()
    alphabet = "abcd0123"
    pool = ["".join(rng.choice(alphabet) for _ in range(rng.randint(1, 10))) for _ in range(400)]
    for _ in range(3000):
        op = rng.random()
        k = rng.choice(pool)
        kb = k.encode("utf-8")
        if op < 0.50:
            r1 = tree.insert(k)
            r2 = kb not in ref
            ref.add(kb)
            assert r1 == r2
        elif op < 0.78:
            r1 = tree.delete(k)
            r2 = kb in ref
            ref.discard(kb)
            assert r1 == r2
        else:
            assert tree.contains(k) == (kb in ref)
    assert len(tree) == len(ref)
    assert tree.ordered_keys() == sorted(ref)
    for pref in ["a", "ab", "0", "d1", "zzz"]:
        pb = pref.encode("utf-8")
        expected = sorted(x for x in ref if x.startswith(pb))
        assert tree.prefix_keys(pref) == expected

    # Regression test: NUL-byte keys must raise ValueError cleanly (no negative shift crash)
    for bad_key in (b"\x00", b"a\x00", "foo\x00bar"):
        try:
            tree.insert(bad_key)
            raise AssertionError(f"Expected ValueError for NUL key {bad_key!r}")
        except ValueError:
            pass

    # Microbenchmark: 2000 inserts + 2000 lookups
    t0 = time.perf_counter()
    bt = CritBitTree()
    keys = [f"key-{i:06d}-{rng.randrange(10000)}" for i in range(2000)]
    for x in keys:
        bt.insert(x)
    t1 = time.perf_counter()
    hits = sum(1 for x in keys if bt.contains(x))
    t2 = time.perf_counter()
    assert hits == 2000
    print(f"CRITBIT SELF-TEST PASS: fuzz=3000 steps, len={len(tree)}, nul_guard=OK, insert2k_ms={(t1-t0)*1000:.2f}, lookup2k_ms={(t2-t1)*1000:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
