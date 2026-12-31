#!/usr/bin/env python3
"""
P16: 2-3 Balanced Search Tree Engine (Insert, Delete, Search, In-Order, Invariant Audit)
Batch: 20261231-gem-57c9 (gem57c9)
"""
import random
import time


class Node:
    __slots__ = ("keys", "children")

    def __init__(self, keys=None, children=None):
        self.keys = list(keys) if keys else []
        self.children = list(children) if children else []

    def is_leaf(self):
        return len(self.children) == 0


class TwoThreeTree:
    def __init__(self):
        self.root = None
        self._size = 0

    def __len__(self):
        return self._size

    def contains(self, key) -> bool:
        cur = self.root
        while cur is not None:
            for i, k in enumerate(cur.keys):
                if key == k:
                    return True
                if key < k:
                    cur = cur.children[i] if cur.children else None
                    break
            else:
                cur = cur.children[-1] if cur.children else None
        return False

    def insert(self, key) -> bool:
        if self.root is None:
            self.root = Node([key])
            self._size = 1
            return True
        res = self._insert_rec(self.root, key)
        if res is None:
            return False
        if isinstance(res, tuple):
            mid_k, left, right = res
            self.root = Node([mid_k], [left, right])
        self._size += 1
        return True

    def _insert_rec(self, node, key):
        if key in node.keys:
            return None
        if node.is_leaf():
            node.keys.append(key)
            node.keys.sort()
            return self._split_if_needed(node)
        idx = 0
        while idx < len(node.keys) and key > node.keys[idx]:
            idx += 1
        res = self._insert_rec(node.children[idx], key)
        if res is None:
            return None
        if isinstance(res, tuple):
            mid_k, left, right = res
            node.keys.insert(idx, mid_k)
            node.children[idx:idx + 1] = [left, right]
            return self._split_if_needed(node)
        return True

    def _split_if_needed(self, node):
        if len(node.keys) <= 2:
            return True
        mid_k = node.keys[1]
        if node.is_leaf():
            left = Node([node.keys[0]])
            right = Node([node.keys[2]])
        else:
            left = Node([node.keys[0]], node.children[:2])
            right = Node([node.keys[2]], node.children[2:])
        return (mid_k, left, right)

    def delete(self, key) -> bool:
        if self.root is None or not self.contains(key):
            return False
        self._delete_rec(self.root, key)
        if len(self.root.keys) == 0:
            self.root = self.root.children[0] if self.root.children else None
        self._size -= 1
        return True

    def _min_key(self, node):
        while not node.is_leaf():
            node = node.children[0]
        return node.keys[0]

    def _delete_rec(self, node, key):
        if node.is_leaf():
            node.keys.remove(key)
            return
        if key in node.keys:
            idx = node.keys.index(key)
            succ = self._min_key(node.children[idx + 1])
            node.keys[idx] = succ
            self._delete_rec(node.children[idx + 1], succ)
            self._fix_underflow(node, idx + 1)
        else:
            idx = 0
            while idx < len(node.keys) and key > node.keys[idx]:
                idx += 1
            self._delete_rec(node.children[idx], key)
            self._fix_underflow(node, idx)

    def _fix_underflow(self, parent, idx):
        child = parent.children[idx]
        if len(child.keys) > 0:
            return
        # Try borrow from left sibling
        if idx > 0 and len(parent.children[idx - 1].keys) == 2:
            left = parent.children[idx - 1]
            child.keys.insert(0, parent.keys[idx - 1])
            parent.keys[idx - 1] = left.keys.pop()
            if not left.is_leaf():
                child.children.insert(0, left.children.pop())
            return
        # Try borrow from right sibling
        if idx + 1 < len(parent.children) and len(parent.children[idx + 1].keys) == 2:
            right = parent.children[idx + 1]
            child.keys.append(parent.keys[idx])
            parent.keys[idx] = right.keys.pop(0)
            if not right.is_leaf():
                child.children.append(right.children.pop(0))
            return
        # Merge with left or right sibling
        if idx > 0:
            left = parent.children[idx - 1]
            left.keys.append(parent.keys.pop(idx - 1))
            if child.children:
                left.children.extend(child.children)
            parent.children.pop(idx)
        else:
            right = parent.children[idx + 1]
            right.keys.insert(0, parent.keys.pop(idx))
            if child.children:
                right.children[0:0] = child.children
            parent.children.pop(idx)

    def inorder(self) -> list:
        out = []
        def dfs(n):
            if n is None:
                return
            if n.is_leaf():
                out.extend(n.keys)
                return
            for i, k in enumerate(n.keys):
                dfs(n.children[i])
                out.append(k)
            dfs(n.children[-1])
        dfs(self.root)
        return out

    def check_invariants(self) -> int:
        if self.root is None:
            return 0
        leaf_depths = set()
        def dfs(n, depth, lo, hi):
            assert 1 <= len(n.keys) <= 2, f"Bad key count {n.keys}"
            for i in range(len(n.keys) - 1):
                assert n.keys[i] < n.keys[i + 1]
            for k in n.keys:
                if lo is not None: assert k > lo
                if hi is not None: assert k < hi
            if n.is_leaf():
                leaf_depths.add(depth)
                return
            assert len(n.children) == len(n.keys) + 1
            for i, ch in enumerate(n.children):
                sub_lo = lo if i == 0 else n.keys[i - 1]
                sub_hi = hi if i == len(n.keys) else n.keys[i]
                dfs(ch, depth + 1, sub_lo, sub_hi)
        dfs(self.root, 1, None, None)
        assert len(leaf_depths) == 1, f"Unbalanced leaf depths: {leaf_depths}"
        return next(iter(leaf_depths))


def self_test():
    rng = random.Random(5716)
    tree = TwoThreeTree()
    ref = set()
    for step in range(3000):
        op = rng.random()
        x = rng.randrange(0, 400)
        if op < 0.55:
            r1 = tree.insert(x)
            r2 = x not in ref
            ref.add(x)
            assert r1 == r2
        elif op < 0.85:
            r1 = tree.delete(x)
            r2 = x in ref
            ref.discard(x)
            assert r1 == r2
        else:
            assert tree.contains(x) == (x in ref)
        if step % 150 == 0:
            tree.check_invariants()
            assert tree.inorder() == sorted(ref)
    h = tree.check_invariants()
    assert tree.inorder() == sorted(ref) and len(tree) == len(ref)

    t0 = time.perf_counter()
    bt = TwoThreeTree()
    for i in range(2000):
        bt.insert(i)
    ins_ms = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    for i in range(2000):
        assert bt.delete(i)
    del_ms = (time.perf_counter() - t1) * 1000
    assert len(bt) == 0 and bt.root is None
    print(f"2-3 TREE SELF-TEST PASS: fuzz=3000, final_size={len(tree)}, height={h}, ins_2000_ms={ins_ms:.2f}, del_2000_ms={del_ms:.2f}")


if __name__ == "__main__":
    self_test()
