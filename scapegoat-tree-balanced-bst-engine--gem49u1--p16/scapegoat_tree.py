#!/usr/bin/env python3
"""
Scapegoat Tree (Galperin & Rivest, SODA 1993) alpha-weight-balanced BST Engine.
Supports insert, delete (with global rebuild on lazy-deleted/shrunk size),
search, range_query, invariant verification, and benchmark self-test.
"""
import argparse
import json
import math
import sys
import random
import time
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class Node:
    key: Any
    val: Any
    left: Optional["Node"] = None
    right: Optional["Node"] = None


class ScapegoatTree:
    def __init__(self, alpha: float = 0.7):
        if not (0.5 < alpha < 1.0):
            raise ValueError("alpha must be strictly between 0.5 and 1.0")
        self.alpha = alpha
        self.root: Optional[Node] = None
        self.size = 0
        self.max_size = 0
        self.rebuild_count = 0

    def _max_allowed_depth(self) -> int:
        if self.size <= 1:
            return 0
        return int(math.floor(math.log(self.size, 1.0 / self.alpha)))

    @staticmethod
    def _subtree_size(node: Optional[Node]) -> int:
        if node is None:
            return 0
        stack = [node]
        cnt = 0
        while stack:
            cur = stack.pop()
            cnt += 1
            if cur.left: stack.append(cur.left)
            if cur.right: stack.append(cur.right)
        return cnt

    @staticmethod
    def _flatten(node: Optional[Node]) -> list[Node]:
        out: list[Node] = []
        stack: list[Node] = []
        cur = node
        while cur or stack:
            while cur:
                stack.append(cur); cur = cur.left
            cur = stack.pop()
            out.append(cur)
            cur = cur.right
        return out

    @classmethod
    def _build_balanced(cls, nodes: list[Node], lo: int, hi: int) -> Optional[Node]:
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        root = nodes[mid]
        root.left = cls._build_balanced(nodes, lo, mid - 1)
        root.right = cls._build_balanced(nodes, mid + 1, hi)
        return root

    def _rebuild(self, node: Optional[Node]) -> Optional[Node]:
        if node is None:
            return None
        self.rebuild_count += 1
        nodes = self._flatten(node)
        return self._build_balanced(nodes, 0, len(nodes) - 1)

    def search(self, key: Any) -> Optional[Any]:
        cur = self.root
        while cur is not None:
            if key == cur.key:
                return cur.val
            cur = cur.left if key < cur.key else cur.right
        return None

    def insert(self, key: Any, val: Any) -> None:
        if self.root is None:
            self.root = Node(key, val)
            self.size = 1
            self.max_size = max(self.max_size, 1)
            return
        path: list[Node] = []
        cur: Optional[Node] = self.root
        while cur is not None:
            path.append(cur)
            if key == cur.key:
                cur.val = val
                return
            if key < cur.key:
                if cur.left is None:
                    cur.left = Node(key, val)
                    path.append(cur.left)
                    break
                cur = cur.left
            else:
                if cur.right is None:
                    cur.right = Node(key, val)
                    path.append(cur.right)
                    break
                cur = cur.right

        self.size += 1
        self.max_size = max(self.max_size, self.size)
        depth = len(path) - 1
        if depth > self._max_allowed_depth():
            # Walk upward to find the deepest scapegoat ancestor violating weight balance
            child_sz = 1
            for i in range(len(path) - 2, -1, -1):
                parent = path[i]
                sibling = parent.right if parent.left is path[i + 1] else parent.left
                parent_sz = child_sz + self._subtree_size(sibling) + 1
                if child_sz > self.alpha * parent_sz:
                    rebuilt = self._rebuild(parent)
                    if i == 0:
                        self.root = rebuilt
                    else:
                        gp = path[i - 1]
                        if gp.left is parent:
                            gp.left = rebuilt
                        else:
                            gp.right = rebuilt
                    break
                child_sz = parent_sz

    def delete(self, key: Any) -> bool:
        parent: Optional[Node] = None
        cur = self.root
        while cur is not None and cur.key != key:
            parent = cur
            cur = cur.left if key < cur.key else cur.right
        if cur is None:
            return False

        if cur.left is not None and cur.right is not None:
            succ_p = cur
            succ = cur.right
            while succ.left is not None:
                succ_p = succ
                succ = succ.left
            cur.key, cur.val = succ.key, succ.val
            parent, cur = succ_p, succ

        child = cur.left if cur.left is not None else cur.right
        if parent is None:
            self.root = child
        elif parent.left is cur:
            parent.left = child
        else:
            parent.right = child

        self.size -= 1
        if self.size == 0:
            self.max_size = 0
        elif self.size < self.alpha * self.max_size:
            self.root = self._rebuild(self.root)
            self.max_size = self.size
        return True

    def range_query(self, lo: Any, hi: Any) -> list[tuple[Any, Any]]:
        res: list[tuple[Any, Any]] = []
        def dfs(n: Optional[Node]):
            if n is None: return
            if n.key > lo: dfs(n.left)
            if lo <= n.key <= hi: res.append((n.key, n.val))
            if n.key < hi: dfs(n.right)
        dfs(self.root)
        return res

    def height(self) -> int:
        def h(n: Optional[Node]) -> int:
            return 0 if n is None else 1 + max(h(n.left), h(n.right))
        return h(self.root)

    def verify_bst(self) -> None:
        nodes = self._flatten(self.root)
        assert len(nodes) == self.size, f"Size mismatch: {len(nodes)} != {self.size}"
        for i in range(1, len(nodes)):
            assert nodes[i - 1].key < nodes[i].key, "BST order violated"


def run_self_test():
    # 1. Adversarial sequential insertion (worst-case for unbalanced BST)
    t_seq = ScapegoatTree(alpha=0.7)
    N = 2000
    t0 = time.perf_counter()
    for i in range(N):
        t_seq.insert(i, i * 10)
    seq_ms = (time.perf_counter() - t0) * 1000.0
    t_seq.verify_bst()
    h_seq = t_seq.height()
    bound = int(math.floor(math.log(N, 1.0 / 0.7))) + 2
    assert h_seq <= bound, f"Height {h_seq} exceeded bound {bound}"
    assert t_seq.range_query(100, 105) == [(k, k * 10) for k in range(100, 106)]

    # 2. Random insert/update/delete parity against Python dict
    rng = random.Random(4916)
    ref: dict[int, int] = {}
    t_rand = ScapegoatTree(alpha=0.65)
    for step in range(3000):
        k = rng.randint(0, 800)
        op = rng.random()
        if op < 0.65:
            v = step
            ref[k] = v
            t_rand.insert(k, v)
        else:
            existed = k in ref
            if existed:
                del ref[k]
            assert t_rand.delete(k) == existed
    t_rand.verify_bst()
    for k, v in ref.items():
        assert t_rand.search(k) == v
    assert t_rand.search(-999) is None

    stats = {
        "seq_n": N,
        "seq_insert_ms": round(seq_ms, 2),
        "seq_height": h_seq,
        "theoretical_bound": bound,
        "seq_rebuilds": t_seq.rebuild_count,
        "rand_final_size": t_rand.size,
        "rand_rebuilds": t_rand.rebuild_count,
    }
    print(f"PASS: Scapegoat Tree verified: {json.dumps(stats)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return 0
    run_self_test(); return 0


if __name__ == "__main__":
    sys.exit(main())
