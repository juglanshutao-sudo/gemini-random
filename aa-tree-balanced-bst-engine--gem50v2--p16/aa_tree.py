#!/usr/bin/env python3
"""AA Tree (Arne Andersson, 1993) Balanced BST Engine with skew/split & differential benchmark (Batch 50 P16)."""
import argparse, json, math, random, sys, time

class Node:
    __slots__ = ("key", "val", "level", "left", "right")
    def __init__(self, key, val, level=1, left=None, right=None):
        self.key = key
        self.val = val
        self.level = level
        self.left = left
        self.right = right

class AATree:
    """Simplified Red-Black Tree using level invariants + two primitives: skew & split."""
    def __init__(self):
        self.root = None
        self.size = 0
        self.skew_count = 0
        self.split_count = 0

    def _level(self, n):
        return 0 if n is None else n.level

    def _skew(self, n):
        if n is None or n.left is None:
            return n
        if n.left.level == n.level:
            self.skew_count += 1
            l = n.left
            n.left = l.right
            l.right = n
            return l
        return n

    def _split(self, n):
        if n is None or n.right is None or n.right.right is None:
            return n
        if n.level == n.right.right.level:
            self.split_count += 1
            r = n.right
            n.right = r.left
            r.left = n
            r.level += 1
            return r
        return n

    def get(self, key):
        cur = self.root
        while cur is not None:
            if key < cur.key:
                cur = cur.left
            elif key > cur.key:
                cur = cur.right
            else:
                return cur.val
        return None

    def put(self, key, val):
        self.root, inserted = self._insert(self.root, key, val)
        if inserted:
            self.size += 1

    def _insert(self, n, key, val):
        if n is None:
            return Node(key, val, 1), True
        if key < n.key:
            n.left, ins = self._insert(n.left, key, val)
        elif key > n.key:
            n.right, ins = self._insert(n.right, key, val)
        else:
            n.val = val
            return n, False
        n = self._skew(n)
        n = self._split(n)
        return n, ins

    def delete(self, key):
        self.root, removed = self._delete(self.root, key)
        if removed:
            self.size -= 1
        return removed

    def _delete(self, n, key):
        if n is None:
            return None, False
        if key < n.key:
            n.left, rem = self._delete(n.left, key)
        elif key > n.key:
            n.right, rem = self._delete(n.right, key)
        else:
            rem = True
            if n.left is None and n.right is None:
                return None, True
            if n.left is None:
                # successor
                succ = n.right
                while succ.left is not None:
                    succ = succ.left
                n.key, n.val = succ.key, succ.val
                n.right, _ = self._delete(n.right, succ.key)
            else:
                # predecessor
                pred = n.left
                while pred.right is not None:
                    pred = pred.right
                n.key, n.val = pred.key, pred.val
                n.left, _ = self._delete(n.left, pred.key)
        if rem:
            # Decrease level if needed
            should_be = min(self._level(n.left), self._level(n.right)) + 1
            if should_be < n.level:
                n.level = should_be
                if n.right is not None and should_be < n.right.level:
                    n.right.level = should_be
            n = self._skew(n)
            n.right = self._skew(n.right)
            if n.right is not None:
                n.right.right = self._skew(n.right.right)
            n = self._split(n)
            n.right = self._split(n.right)
        return n, rem

    def height(self):
        def _h(n):
            return 0 if n is None else 1 + max(_h(n.left), _h(n.right))
        return _h(self.root)

    def verify_invariants(self):
        """Verify BST order and all 5 Arne Andersson AA-tree level invariants."""
        keys = []
        def dfs(n):
            if n is None:
                return
            if n.left is None and n.right is None:
                assert n.level == 1, f"Leaf level {n.level} != 1"
            if n.left is not None:
                assert n.left.level == n.level - 1, f"Left level violation: {n.left.level} vs {n.level}"
            if n.right is not None:
                assert n.right.level in (n.level, n.level - 1), f"Right level violation: {n.right.level} vs {n.level}"
                if n.right.right is not None:
                    assert n.right.right.level < n.level, "Right grandchild level violation"
            if n.level > 1:
                assert n.left is not None and n.right is not None, "Internal node missing child"
            dfs(n.left)
            keys.append(n.key)
            dfs(n.right)
        dfs(self.root)
        assert keys == sorted(keys) and len(keys) == self.size
        return True

def run_self_test():
    # 1. Sequential insertion stress test (N=2000)
    t = AATree()
    t0 = time.perf_counter()
    for i in range(2000):
        t.put(i, i * 3)
    ms = (time.perf_counter() - t0) * 1000.0
    t.verify_invariants()
    h = t.height()
    bound = int(2 * math.log2(2000 + 1))
    assert h <= bound, f"Height {h} > {bound}"

    # 2. 3000-step random differential test vs Python dict
    rng = random.Random(5016)
    t2 = AATree()
    ref = {}
    for _ in range(3000):
        op = rng.random()
        k = rng.randint(0, 600)
        if op < 0.55:
            v = rng.randint(0, 10000)
            t2.put(k, v); ref[k] = v
        elif op < 0.85:
            assert t2.delete(k) == (ref.pop(k, None) is not None)
        else:
            assert t2.get(k) == ref.get(k)
    t2.verify_invariants()
    for k, v in ref.items():
        assert t2.get(k) == v
    print("PASS: AA Tree verified:", json.dumps({
        "seq_n": 2000, "seq_insert_ms": round(ms, 2), "seq_height": h,
        "theoretical_2log2_bound": bound, "skews": t.skew_count, "splits": t.split_count,
        "rand_final_size": t2.size, "rand_height": t2.height()
    }))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    run_self_test()
    return 0

if __name__ == "__main__":
    sys.exit(main())
