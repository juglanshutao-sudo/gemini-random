#!/usr/bin/env python3
"""Weak AVL (WAVL) Tree Engine (Haeupler, Sen & Tarjan 2015) with strict invariant verification."""
import random, time

class Node:
    __slots__ = ("key", "val", "rank", "left", "right", "parent")
    def __init__(self, key, val=None, parent=None):
        self.key = key
        self.val = val
        self.rank = 0
        self.left = None
        self.right = None
        self.parent = parent

def _rank(n):
    return -1 if n is None else n.rank

class WAVLTree:
    def __init__(self):
        self.root = None
        self.size = 0
        self.rotations = 0

    def _rotate_left(self, x):
        y = x.right
        x.right = y.left
        if y.left is not None:
            y.left.parent = x
        y.parent = x.parent
        if x.parent is None:
            self.root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y
        self.rotations += 1

    def _rotate_right(self, y):
        x = y.left
        y.left = x.right
        if x.right is not None:
            x.right.parent = y
        x.parent = y.parent
        if y.parent is None:
            self.root = x
        elif y is y.parent.left:
            y.parent.left = x
        else:
            y.parent.right = x
        x.right = y
        y.parent = x
        self.rotations += 1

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

    def __contains__(self, key):
        cur = self.root
        while cur is not None:
            if key < cur.key: cur = cur.left
            elif key > cur.key: cur = cur.right
            else: return True
        return False

    def insert(self, key, val=True):
        if self.root is None:
            self.root = Node(key, val)
            self.size = 1
            return
        cur = self.root
        while True:
            if key < cur.key:
                if cur.left is None:
                    node = Node(key, val, cur)
                    cur.left = node
                    self.size += 1
                    break
                cur = cur.left
            elif key > cur.key:
                if cur.right is None:
                    node = Node(key, val, cur)
                    cur.right = node
                    self.size += 1
                    break
                cur = cur.right
            else:
                cur.val = val
                return
        # Rebalance bottom-up if parent was a leaf (rank 0 -> 0-child violation)
        p = node.parent
        if p.rank == 0:
            self._rebalance_insert(node)

    def _rebalance_insert(self, x):
        while x.parent is not None:
            p = x.parent
            if p.rank - x.rank > 0:
                return
            sib = p.right if x is p.left else p.left
            if p.rank - _rank(sib) == 1:
                # Promote p
                p.rank += 1
                x = p
            else:
                # p is (0, 2): single or double rotation
                if x is p.left:
                    if x.rank - _rank(x.right) == 2:
                        self._rotate_right(p)
                        p.rank -= 1
                    else:
                        y = x.right
                        self._rotate_left(x)
                        self._rotate_right(p)
                        y.rank += 1
                        x.rank -= 1
                        p.rank -= 1
                else:
                    if x.rank - _rank(x.left) == 2:
                        self._rotate_left(p)
                        p.rank -= 1
                    else:
                        y = x.left
                        self._rotate_right(x)
                        self._rotate_left(p)
                        y.rank += 1
                        x.rank -= 1
                        p.rank -= 1
                return

    def delete(self, key):
        z = self.root
        while z is not None and z.key != key:
            z = z.left if key < z.key else z.right
        if z is None:
            return False
        if z.left is not None and z.right is not None:
            # Swap with in-order successor
            s = z.right
            while s.left is not None:
                s = s.left
            z.key, z.val = s.key, s.val
            z = s
        # Now z has at most one child
        child = z.left if z.left is not None else z.right
        p = z.parent
        if child is not None:
            child.parent = p
        if p is None:
            self.root = child
            self.size -= 1
            return True
        if z is p.left:
            p.left = child
        else:
            p.right = child
        self.size -= 1

        # Check (2,2) leaf violation or 3-child violation at p
        if p.left is None and p.right is None:
            if p.rank > 0:
                p.rank = 0
                if p.parent is not None and p.parent.rank - p.rank == 3:
                    self._rebalance_delete(p, p.parent)
        elif p.rank - _rank(child) == 3:
            self._rebalance_delete(child, p)
        return True

    def _rebalance_delete(self, x, p):
        while p is not None and p.rank - _rank(x) == 3:
            sib = p.right if x is p.left else p.left
            if p.rank - _rank(sib) == 2:
                # Demote p
                p.rank -= 1
                x, p = p, p.parent
            else:
                # sib is a 1-child of p (so sib cannot be None because p.rank >= 2)
                dl = sib.rank - _rank(sib.left)
                dr = sib.rank - _rank(sib.right)
                if dl == 2 and dr == 2:
                    # Double demote p and sib
                    p.rank -= 1
                    sib.rank -= 1
                    x, p = p, p.parent
                else:
                    if x is p.left:
                        if dr == 1:
                            self._rotate_left(p)
                            sib.rank += 1
                            p.rank -= 1
                            if p.left is None and p.right is None:
                                p.rank -= 1
                        else:
                            v = sib.left
                            self._rotate_right(sib)
                            self._rotate_left(p)
                            v.rank += 2
                            sib.rank -= 1
                            p.rank -= 2
                    else:
                        if dl == 1:
                            self._rotate_right(p)
                            sib.rank += 1
                            p.rank -= 1
                            if p.left is None and p.right is None:
                                p.rank -= 1
                        else:
                            v = sib.right
                            self._rotate_left(sib)
                            self._rotate_right(p)
                            v.rank += 2
                            sib.rank -= 1
                            p.rank -= 2
                    return

    def height(self):
        def h(n):
            return 0 if n is None else 1 + max(h(n.left), h(n.right))
        return h(self.root)

    def inorder(self):
        out = []
        def dfs(n):
            if n is None: return
            dfs(n.left); out.append(n.key); dfs(n.right)
        dfs(self.root)
        return out

    def assert_invariants(self):
        count = 0
        def check(n, lo, hi, parent):
            nonlocal count
            if n is None:
                return
            count += 1
            assert n.parent is parent, "Parent pointer mismatch"
            if lo is not None: assert n.key > lo, "BST order violated (lo)"
            if hi is not None: assert n.key < hi, "BST order violated (hi)"
            dl = n.rank - _rank(n.left)
            dr = n.rank - _rank(n.right)
            assert dl in (1, 2) and dr in (1, 2), f"Invalid rank diffs ({dl},{dr}) at key={n.key}"
            if n.left is None and n.right is None:
                assert n.rank == 0, f"(2,2) leaf violation at key={n.key}, rank={n.rank}"
            check(n.left, lo, n.key, n)
            check(n.right, n.key, hi, n)
        check(self.root, None, None, None)
        assert count == self.size, f"Size mismatch: {count} != {self.size}"

def run_tests():
    # 1. 3,000-step differential fuzz test against Python set
    rng = random.Random(20261231)
    t = WAVLTree()
    ref = set()
    for step in range(3000):
        k = rng.randint(0, 400)
        if rng.random() < 0.58:
            t.insert(k, k * 2)
            ref.add(k)
        else:
            r1 = t.delete(k)
            r2 = k in ref
            if r2: ref.remove(k)
            assert r1 == r2, f"Delete mismatch at step {step}, k={k}"
        if step % 150 == 0:
            t.assert_invariants()
            assert t.inorder() == sorted(ref)
    t.assert_invariants()
    assert t.inorder() == sorted(ref)

    # 2. Sequential 2,000-key benchmark
    t_seq = WAVLTree()
    t0 = time.perf_counter()
    for i in range(2000):
        t_seq.insert(i, i)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    t_seq.assert_invariants()
    h_seq = t_seq.height()
    # WAVL insert-only is strictly AVL: h <= 1.44 * log2(2002) ~ 15.8 -> <= 16
    assert h_seq <= 16, f"Insert-only WAVL height {h_seq} exceeded AVL bound!"
    print(f"WAVL_SELF_TEST PASS: fuzz_size={t.size} seq_2000_ms={dt_ms:.2f} seq_height={h_seq} seq_rotations={t_seq.rotations}")

if __name__ == "__main__":
    run_tests()
