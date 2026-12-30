#!/usr/bin/env python3
"""Nievergelt-Reingold Weight-Balanced BB[alpha] Binary Search Tree Engine (Adams/Hirai-Yamamoto safe parameters)."""
import argparse, json, math, random, time

# Hirai & Yamamoto (2011) proven valid integer parameters: delta=3, gamma=2 (alpha = 1/(delta+1) = 0.25)
DELTA = 3
GAMMA = 2

class Node:
    __slots__ = ("key", "val", "left", "right", "size")
    def __init__(self, key, val):
        self.key = key; self.val = val
        self.left = None; self.right = None; self.size = 1

def _sz(n): return n.size if n is not None else 0
def _wt(n): return _sz(n) + 1  # weight = size + 1 (external leaves)
def _upd(n): n.size = 1 + _sz(n.left) + _sz(n.right); return n

class BBAlphaTree:
    def __init__(self):
        self.root = None
        self.rotations = 0

    def __len__(self): return _sz(self.root)

    def _rot_left(self, x):
        self.rotations += 1
        y = x.right; x.right = y.left; y.left = _upd(x)
        return _upd(y)

    def _rot_right(self, y):
        self.rotations += 1
        x = y.left; y.left = x.right; x.right = _upd(y)
        return _upd(x)

    def _balance(self, n):
        _upd(n)
        wl, wr = _wt(n.left), _wt(n.right)
        if wl > DELTA * wr:
            if _wt(n.left.right) >= GAMMA * _wt(n.left.left):
                n.left = self._rot_left(n.left)
            return self._rot_right(n)
        if wr > DELTA * wl:
            if _wt(n.right.left) >= GAMMA * _wt(n.right.right):
                n.right = self._rot_right(n.right)
            return self._rot_left(n)
        return n

    def get(self, key, default=None):
        cur = self.root
        while cur is not None:
            if key < cur.key: cur = cur.left
            elif key > cur.key: cur = cur.right
            else: return cur.val
        return default

    def put(self, key, val):
        def _ins(n):
            if n is None: return Node(key, val)
            if key < n.key: n.left = _ins(n.left)
            elif key > n.key: n.right = _ins(n.right)
            else: n.val = val; return n
            return self._balance(n)
        self.root = _ins(self.root)

    def delete(self, key):
        def _pop_min(n):
            if n.left is None: return n, n.right
            mn, n.left = _pop_min(n.left)
            return mn, self._balance(n)
        def _del(n):
            if n is None: return None
            if key < n.key: n.left = _del(n.left)
            elif key > n.key: n.right = _del(n.right)
            else:
                if n.left is None: return n.right
                if n.right is None: return n.left
                succ, new_r = _pop_min(n.right)
                succ.left = n.left; succ.right = new_r
                return self._balance(succ)
            return self._balance(n)
        self.root = _del(self.root)

    def kth(self, k):
        """0-indexed order statistic in O(log n) using subtree sizes."""
        if k < 0 or k >= len(self): raise IndexError(k)
        cur = self.root
        while cur is not None:
            ls = _sz(cur.left)
            if k < ls: cur = cur.left
            elif k == ls: return (cur.key, cur.val)
            else: k -= ls + 1; cur = cur.right

    def height(self):
        def _h(n): return 0 if n is None else 1 + max(_h(n.left), _h(n.right))
        return _h(self.root)

    def verify_invariants(self):
        def _chk(n, lo, hi):
            if n is None: return 0
            if lo is not None and not (lo < n.key): raise AssertionError("BST lo violation")
            if hi is not None and not (n.key < hi): raise AssertionError("BST hi violation")
            ls = _chk(n.left, lo, n.key)
            rs = _chk(n.right, n.key, hi)
            if n.size != 1 + ls + rs: raise AssertionError("size mismatch")
            wl, wr = ls + 1, rs + 1
            if wl > DELTA * wr or wr > DELTA * wl:
                raise AssertionError(f"BB[alpha] weight violation: wl={wl}, wr={wr}")
            return n.size
        _chk(self.root, None, None)

def run_self_test():
    # 1. Worst-case sequential insert (2000 keys)
    t = BBAlphaTree()
    t0 = time.perf_counter()
    for i in range(2000):
        t.put(i, i * 3)
    seq_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    t.verify_invariants()
    h = t.height()
    # Theoretical bound for alpha=0.25: log_{4/3}(n+1)
    bound = int(math.ceil(math.log(2001) / math.log(4.0 / 3.0)))
    assert h <= bound, f"Height {h} > {bound}"
    assert t.kth(0) == (0, 0) and t.kth(1000) == (1000, 3000) and t.kth(1999) == (1999, 5997)

    # 2. 3000-step random differential test vs dict + periodic invariant checks
    rng = random.Random(5116)
    t2 = BBAlphaTree(); ref = {}
    for step in range(1, 3001):
        op = rng.random(); k = rng.randint(0, 600)
        if op < 0.55:
            v = rng.randint(0, 99999); t2.put(k, v); ref[k] = v
        elif op < 0.85:
            t2.delete(k); ref.pop(k, None)
        else:
            assert t2.get(k) == ref.get(k)
        assert len(t2) == len(ref)
        if step % 150 == 0:
            t2.verify_invariants()
            if ref:
                skeys = sorted(ref.keys())
                idx = rng.randrange(len(skeys))
                assert t2.kth(idx) == (skeys[idx], ref[skeys[idx]])
    t2.verify_invariants()
    out = {"seq_n": 2000, "seq_insert_ms": seq_ms, "seq_height": h, "theoretical_bound": bound, "rotations": t.rotations, "rand_final_size": len(t2), "rand_height": t2.height()}
    print("PASS: BB[alpha] Tree verified:", json.dumps(out))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="BB[alpha] Weight-Balanced BST Engine")
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    run_self_test()
