#!/usr/bin/env python3
"""
P16: WAVL Tree (Weak AVL Tree — Haeupler, Sen & Tarjan 2015) Balanced BST Engine
Batch: 20270101-gem-75x9 (gem75x9)

Invariants:
  - Missing child (None) has rank -1.
  - Every node x has rank differences d(x, left) = rank(x) - rank(left) in {1, 2}
    and d(x, right) = rank(x) - rank(right) in {1, 2}.
  - Every leaf (both children None) has rank 0 (i.e., a (1,1)-node).
"""
import argparse
import random
import sys
import time


class Node:
    __slots__ = ("key", "rank", "left", "right", "parent")

    def __init__(self, key, parent=None):
        self.key = key
        self.rank = 0
        self.left = None
        self.right = None
        self.parent = parent


def _rk(node) -> int:
    return -1 if node is None else node.rank


class WAVLTree:
    def __init__(self):
        self.root = None
        self._size = 0

    def __len__(self):
        return self._size

    def contains(self, key) -> bool:
        cur = self.root
        while cur is not None:
            if key == cur.key:
                return True
            cur = cur.left if key < cur.key else cur.right
        return False

    def _rotate_left(self, x: Node):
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

    def _rotate_right(self, x: Node):
        y = x.left
        x.left = y.right
        if y.right is not None:
            y.right.parent = x
        y.parent = x.parent
        if x.parent is None:
            self.root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.right = x
        x.parent = y

    def insert(self, key) -> bool:
        if self.root is None:
            self.root = Node(key)
            self._size = 1
            return True
        cur = self.root
        parent = None
        while cur is not None:
            if key == cur.key:
                return False
            parent = cur
            cur = cur.left if key < cur.key else cur.right
        node = Node(key, parent)
        if key < parent.key:
            parent.left = node
        else:
            parent.right = node
        self._size += 1
        self._rebalance_insert(node)
        return True

    def _rebalance_insert(self, x: Node):
        p = x.parent
        while p is not None and p.rank == x.rank:
            # 0-child violation at (p, x)
            sib = p.right if x is p.left else p.left
            if p.rank - _rk(sib) == 1:
                # Promote p
                p.rank += 1
                x = p
                p = x.parent
            else:
                # sib is a 2-child: single or double rotation
                if x is p.left:
                    if x.rank - _rk(x.right) == 2:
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
                    if x.rank - _rk(x.left) == 2:
                        self._rotate_left(p)
                        p.rank -= 1
                    else:
                        y = x.left
                        self._rotate_right(x)
                        self._rotate_left(p)
                        y.rank += 1
                        x.rank -= 1
                        p.rank -= 1
                break

    def delete(self, key) -> bool:
        cur = self.root
        while cur is not None and cur.key != key:
            cur = cur.left if key < cur.key else cur.right
        if cur is None:
            return False
        if cur.left is not None and cur.right is not None:
            succ = cur.right
            while succ.left is not None:
                succ = succ.left
            cur.key = succ.key
            cur = succ
        child = cur.left if cur.left is not None else cur.right
        p = cur.parent
        if child is not None:
            child.parent = p
        if p is None:
            self.root = child
            self._size -= 1
            return True
        is_left = cur is p.left
        if is_left:
            p.left = child
        else:
            p.right = child
        self._size -= 1
        # If p became a (2,2)-leaf, demote p to rank 0 and continue from p
        if p.left is None and p.right is None and p.rank == 1:
            p.rank = 0
            if p.parent is not None and p.parent.rank - p.rank == 3:
                self._rebalance_delete(p, p.parent, p is p.parent.left)
        elif p.rank - _rk(child) == 3:
            self._rebalance_delete(child, p, is_left)
        return True

    def _rebalance_delete(self, x, p: Node, x_is_left: bool):
        while p is not None and p.rank - _rk(x) == 3:
            y = p.right if x_is_left else p.left
            if p.rank - _rk(y) == 2:
                # Demote p
                p.rank -= 1
            else:
                # y is a 1-child (so y cannot be None)
                d_yl = y.rank - _rk(y.left)
                d_yr = y.rank - _rk(y.right)
                if d_yl == 2 and d_yr == 2:
                    # Double demote p and y
                    p.rank -= 1
                    y.rank -= 1
                else:
                    if x_is_left:
                        if d_yr == 1:
                            self._rotate_left(p)
                            y.rank += 1
                            p.rank -= 1
                            if p.left is None and p.right is None:
                                p.rank = 0
                        else:
                            z = y.left
                            self._rotate_right(y)
                            self._rotate_left(p)
                            z.rank += 2
                            y.rank -= 1
                            p.rank -= 2
                    else:
                        if d_yl == 1:
                            self._rotate_right(p)
                            y.rank += 1
                            p.rank -= 1
                            if p.left is None and p.right is None:
                                p.rank = 0
                        else:
                            z = y.right
                            self._rotate_left(y)
                            self._rotate_right(p)
                            z.rank += 2
                            y.rank -= 1
                            p.rank -= 2
                    break
            x = p
            p = x.parent
            if p is not None:
                x_is_left = x is p.left

    def inorder(self) -> list:
        out = []
        def _dfs(n):
            if n is None: return
            _dfs(n.left); out.append(n.key); _dfs(n.right)
        _dfs(self.root)
        return out

    def check_invariants(self) -> int:
        count = 0
        def _chk(n, parent):
            nonlocal count
            if n is None: return
            assert n.parent is parent, "Parent pointer mismatch"
            dl = n.rank - _rk(n.left)
            dr = n.rank - _rk(n.right)
            assert dl in (1, 2) and dr in (1, 2), f"Rank diff violation at {n.key}: dl={dl}, dr={dr}"
            if n.left is None and n.right is None:
                assert n.rank == 0, f"Leaf {n.key} has non-zero rank {n.rank}"
            count += 1
            _chk(n.left, n)
            _chk(n.right, n)
        _chk(self.root, None)
        assert count == self._size, f"Size mismatch {count} != {self._size}"
        return count


def self_test() -> int:
    rng = random.Random(7516)
    tree = WAVLTree()
    ref = set()
    for step in range(3000):
        k = rng.randrange(0, 400)
        if rng.random() < 0.58:
            assert tree.insert(k) == (k not in ref)
            ref.add(k)
        else:
            assert tree.delete(k) == (k in ref)
            ref.discard(k)
        if step % 15 == 0:
            tree.check_invariants()
    tree.check_invariants()
    assert tree.inorder() == sorted(ref)

    t0 = time.perf_counter()
    b = WAVLTree()
    for i in range(4000):
        b.insert((i * 2654435761) & 0xFFFFF)
    t_ins = (time.perf_counter() - t0) * 1000
    b.check_invariants()
    t1 = time.perf_counter()
    for i in range(2000):
        b.delete((i * 2654435761) & 0xFFFFF)
    t_del = (time.perf_counter() - t1) * 1000
    b.check_invariants()
    print(f"WAVL SELF-TEST PASS: fuzz=3000 steps, final_len={len(tree)}, ins4k_ms={t_ins:.2f}, del2k_ms={t_del:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="WAVL Tree Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test())
