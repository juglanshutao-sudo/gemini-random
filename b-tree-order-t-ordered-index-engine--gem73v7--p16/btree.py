#!/usr/bin/env python3
"""
P16: CLRS B-Tree (Minimum Degree t >= 2) Ordered Key-Value Index Engine
Batch: 20261231-gem-73v7 (gem73v7)
"""
import bisect
import random
import time


class _Node:
    __slots__ = ("leaf", "keys", "vals", "children")

    def __init__(self, leaf: bool = True):
        self.leaf = leaf
        self.keys = []
        self.vals = []
        self.children = []


class BTree:
    def __init__(self, t: int = 3):
        if t < 2:
            raise ValueError("Minimum degree t must be >= 2")
        self.t = t
        self.root = _Node(leaf=True)
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def get(self, key, default=None):
        node = self.root
        while True:
            i = bisect.bisect_left(node.keys, key)
            if i < len(node.keys) and node.keys[i] == key:
                return node.vals[i]
            if node.leaf:
                return default
            node = node.children[i]

    def _split_child(self, parent: _Node, idx: int):
        t = self.t
        y = parent.children[idx]
        z = _Node(leaf=y.leaf)
        mid_k, mid_v = y.keys[t - 1], y.vals[t - 1]
        z.keys = y.keys[t:]
        z.vals = y.vals[t:]
        y.keys = y.keys[:t - 1]
        y.vals = y.vals[:t - 1]
        if not y.leaf:
            z.children = y.children[t:]
            y.children = y.children[:t]
        parent.keys.insert(idx, mid_k)
        parent.vals.insert(idx, mid_v)
        parent.children.insert(idx + 1, z)

    def put(self, key, val):
        # Update in place if exists
        node = self.root
        while True:
            i = bisect.bisect_left(node.keys, key)
            if i < len(node.keys) and node.keys[i] == key:
                node.vals[i] = val
                return
            if node.leaf:
                break
            node = node.children[i]
        r = self.root
        if len(r.keys) == 2 * self.t - 1:
            s = _Node(leaf=False)
            s.children.append(r)
            self.root = s
            self._split_child(s, 0)
            self._insert_nonfull(s, key, val)
        else:
            self._insert_nonfull(r, key, val)
        self._size += 1

    def _insert_nonfull(self, x: _Node, key, val):
        i = bisect.bisect_left(x.keys, key)
        if x.leaf:
            x.keys.insert(i, key)
            x.vals.insert(i, val)
        else:
            if len(x.children[i].keys) == 2 * self.t - 1:
                self._split_child(x, i)
                if key > x.keys[i]:
                    i += 1
            self._insert_nonfull(x.children[i], key, val)

    def delete(self, key) -> bool:
        if self.get(key, _SENTINEL) is _SENTINEL:
            return False
        self._delete(self.root, key)
        if not self.root.leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]
        self._size -= 1
        return True

    def _delete(self, x: _Node, key):
        t = self.t
        i = bisect.bisect_left(x.keys, key)
        if i < len(x.keys) and x.keys[i] == key:
            if x.leaf:
                x.keys.pop(i); x.vals.pop(i)
            else:
                if len(x.children[i].keys) >= t:
                    pk, pv = self._get_pred(x.children[i])
                    x.keys[i], x.vals[i] = pk, pv
                    self._delete(x.children[i], pk)
                elif len(x.children[i + 1].keys) >= t:
                    sk, sv = self._get_succ(x.children[i + 1])
                    x.keys[i], x.vals[i] = sk, sv
                    self._delete(x.children[i + 1], sk)
                else:
                    self._merge(x, i)
                    self._delete(x.children[i], key)
        elif not x.leaf:
            if len(x.children[i].keys) < t:
                i = self._fill(x, i)
            self._delete(x.children[i], key)

    def _get_pred(self, node: _Node):
        while not node.leaf:
            node = node.children[-1]
        return node.keys[-1], node.vals[-1]

    def _get_succ(self, node: _Node):
        while not node.leaf:
            node = node.children[0]
        return node.keys[0], node.vals[0]

    def _merge(self, x: _Node, idx: int):
        child = x.children[idx]
        sib = x.children.pop(idx + 1)
        child.keys.append(x.keys.pop(idx))
        child.vals.append(x.vals.pop(idx))
        child.keys.extend(sib.keys)
        child.vals.extend(sib.vals)
        if not child.leaf:
            child.children.extend(sib.children)

    def _fill(self, x: _Node, idx: int) -> int:
        t = self.t
        if idx > 0 and len(x.children[idx - 1].keys) >= t:
            c, prev = x.children[idx], x.children[idx - 1]
            c.keys.insert(0, x.keys[idx - 1]); c.vals.insert(0, x.vals[idx - 1])
            x.keys[idx - 1], x.vals[idx - 1] = prev.keys.pop(), prev.vals.pop()
            if not c.leaf:
                c.children.insert(0, prev.children.pop())
            return idx
        if idx < len(x.children) - 1 and len(x.children[idx + 1].keys) >= t:
            c, nxt = x.children[idx], x.children[idx + 1]
            c.keys.append(x.keys[idx]); c.vals.append(x.vals[idx])
            x.keys[idx], x.vals[idx] = nxt.keys.pop(0), nxt.vals.pop(0)
            if not c.leaf:
                c.children.append(nxt.children.pop(0))
            return idx
        if idx < len(x.children) - 1:
            self._merge(x, idx)
            return idx
        self._merge(x, idx - 1)
        return idx - 1

    def range_scan(self, lo, hi):
        out = []
        def dfs(node):
            i = bisect.bisect_left(node.keys, lo)
            while i < len(node.keys):
                if not node.leaf:
                    dfs(node.children[i])
                if node.keys[i] > hi:
                    return
                if node.keys[i] >= lo:
                    out.append((node.keys[i], node.vals[i]))
                i += 1
            if not node.leaf:
                dfs(node.children[i])
        dfs(self.root)
        return out

    def check_invariants(self):
        depths = set()
        def dfs(node, depth, is_root, lo, hi):
            if not is_root:
                assert self.t - 1 <= len(node.keys) <= 2 * self.t - 1, f"Key count invariant violated: {len(node.keys)}"
            else:
                assert len(node.keys) <= 2 * self.t - 1
            for j in range(len(node.keys) - 1):
                assert node.keys[j] < node.keys[j + 1]
            if lo is not None and node.keys:
                assert node.keys[0] > lo
            if hi is not None and node.keys:
                assert node.keys[-1] < hi
            if node.leaf:
                depths.add(depth)
            else:
                assert len(node.children) == len(node.keys) + 1
                for j, ch in enumerate(node.children):
                    clo = node.keys[j - 1] if j > 0 else lo
                    chi = node.keys[j] if j < len(node.keys) else hi
                    dfs(ch, depth + 1, False, clo, chi)
        dfs(self.root, 0, True, None, None)
        assert len(depths) == 1, f"Unbalanced leaf depths: {depths}"


_SENTINEL = object()


def self_test():
    rng = random.Random(73016)
    bt = BTree(t=3)
    ref = {}
    for step in range(3000):
        op = rng.random()
        k = rng.randint(0, 600)
        if op < 0.55:
            v = step
            bt.put(k, v); ref[k] = v
        elif op < 0.85:
            res = bt.delete(k)
            exp = k in ref
            if exp:
                del ref[k]
            assert res == exp
        else:
            assert bt.get(k) == ref.get(k)
        if step % 300 == 0:
            bt.check_invariants()
    bt.check_invariants()
    assert len(bt) == len(ref)
    assert bt.range_scan(100, 250) == sorted((k, v) for k, v in ref.items() if 100 <= k <= 250)

    # Benchmark 5,000 inserts + 5,000 lookups
    t0 = time.perf_counter()
    bt2 = BTree(t=8)
    keys = list(range(5000))
    rng.shuffle(keys)
    for k in keys:
        bt2.put(k, k * 2)
    t1 = time.perf_counter()
    for k in keys:
        assert bt2.get(k) == k * 2
    t2 = time.perf_counter()
    bt2.check_invariants()
    print(f"BTREE SELF-TEST PASS: fuzz=3000 steps, final_len={len(bt)}, ins5k_ms={(t1-t0)*1000:.2f}, get5k_ms={(t2-t1)*1000:.2f}")


if __name__ == "__main__":
    self_test()
