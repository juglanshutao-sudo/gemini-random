"""Pairing Heap & Binomial Heap Meldable Priority Queue Engine (V2: full decrease_key & invariants on both)."""
from __future__ import annotations
import argparse
import json
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple


@dataclass
class PairingNode:
    key: Any
    val: Any = None
    child: Optional["PairingNode"] = None
    sibling: Optional["PairingNode"] = None
    prev: Optional["PairingNode"] = None
    active: bool = True


class PairingHeap:
    def __init__(self) -> None:
        self.root: Optional[PairingNode] = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _link(a: Optional[PairingNode], b: Optional[PairingNode]) -> Optional[PairingNode]:
        if a is None:
            return b
        if b is None:
            return a
        if b.key < a.key:
            a, b = b, a
        b.prev = a
        b.sibling = a.child
        if a.child is not None:
            a.child.prev = b
        a.child = b
        a.sibling = None
        a.prev = None
        return a

    def push(self, key: Any, val: Any = None) -> PairingNode:
        node = PairingNode(key=key, val=val, active=True)
        self.root = self._link(self.root, node)
        self._size += 1
        return node

    def meld(self, other: "PairingHeap") -> None:
        if other is self or other.root is None:
            return
        self.root = self._link(self.root, other.root)
        self._size += other._size
        other.root = None
        other._size = 0

    def pop_min(self) -> Tuple[Any, Any]:
        if self.root is None:
            raise IndexError("pop_min from empty PairingHeap")
        old_root = self.root
        old_root.active = False
        out = (old_root.key, old_root.val)
        children: List[PairingNode] = []
        cur = old_root.child
        while cur is not None:
            nxt = cur.sibling
            cur.sibling = None; cur.prev = None
            children.append(cur)
            cur = nxt
        old_root.child = None
        self._size -= 1
        if not children:
            self.root = None
            return out
        paired: List[PairingNode] = []
        for i in range(0, len(children), 2):
            if i + 1 < len(children):
                paired.append(self._link(children[i], children[i + 1]))
            else:
                paired.append(children[i])
        res = paired[-1]
        for i in range(len(paired) - 2, -1, -1):
            res = self._link(paired[i], res)
        self.root = res
        return out

    def decrease_key(self, node: PairingNode, new_key: Any) -> None:
        if not node.active:
            raise ValueError("Cannot decrease_key on a popped/detached node")
        if new_key > node.key:
            raise ValueError("new_key must be <= current key")
        node.key = new_key
        if node is self.root:
            return
        if node.prev is None:
            raise ValueError("Corrupted or detached PairingNode (prev is None)")
        if node.prev.child is node:
            node.prev.child = node.sibling
        else:
            node.prev.sibling = node.sibling
        if node.sibling is not None:
            node.sibling.prev = node.prev
        node.prev = None
        node.sibling = None
        self.root = self._link(self.root, node)

    def verify_invariants(self) -> bool:
        if self.root is None:
            return self._size == 0
        if self.root.prev is not None or self.root.sibling is not None:
            return False
        visited: set[int] = set()

        def _walk(nd: PairingNode) -> bool:
            nid = id(nd)
            if nid in visited or not nd.active:
                return False
            visited.add(nid)
            ch = nd.child
            expected_prev = nd
            while ch is not None:
                if ch.prev is not expected_prev or ch.key < nd.key or not _walk(ch):
                    return False
                expected_prev = ch
                ch = ch.sibling
            return True

        return _walk(self.root) and len(visited) == self._size


@dataclass
class BinomialNode:
    key: Any
    val: Any = None
    degree: int = 0
    parent: Optional["BinomialNode"] = None
    children: List["BinomialNode"] = field(default_factory=list)


class BinomialHeap:
    def __init__(self) -> None:
        self.trees: List[BinomialNode] = []
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _merge_trees(a: BinomialNode, b: BinomialNode) -> BinomialNode:
        if b.key < a.key:
            a, b = b, a
        b.parent = a
        a.children.append(b)
        a.degree += 1
        return a

    def _consolidate(self, combined: List[BinomialNode]) -> None:
        by_deg: dict[int, BinomialNode] = {}
        for t in combined:
            t.parent = None
            while t.degree in by_deg:
                other = by_deg.pop(t.degree)
                t = self._merge_trees(t, other)
            by_deg[t.degree] = t
        self.trees = [by_deg[d] for d in sorted(by_deg)]

    def push(self, key: Any, val: Any = None) -> BinomialNode:
        nd = BinomialNode(key=key, val=val)
        self._consolidate(self.trees + [nd])
        self._size += 1
        return nd

    def meld(self, other: "BinomialHeap") -> None:
        if other is self or not other.trees:
            return
        self._consolidate(self.trees + other.trees)
        self._size += other._size
        other.trees = []
        other._size = 0

    def pop_min(self) -> Tuple[Any, Any]:
        if not self.trees:
            raise IndexError("pop_min from empty BinomialHeap")
        min_idx = min(range(len(self.trees)), key=lambda i: self.trees[i].key)
        min_node = self.trees.pop(min_idx)
        for ch in min_node.children:
            ch.parent = None
        self._consolidate(self.trees + min_node.children)
        self._size -= 1
        return min_node.key, min_node.val

    def decrease_key(self, node: BinomialNode, new_key: Any) -> None:
        if new_key > node.key:
            raise ValueError("new_key must be <= current key")
        node.key = new_key
        cur = node
        while cur.parent is not None and cur.key < cur.parent.key:
            cur.key, cur.parent.key = cur.parent.key, cur.key
            cur.val, cur.parent.val = cur.parent.val, cur.val
            cur = cur.parent

    def verify_invariants(self) -> bool:
        prev_deg = -1
        total = 0

        def _check_tree(nd: BinomialNode, parent: Optional[BinomialNode]) -> Tuple[bool, int]:
            if nd.parent is not parent or len(nd.children) != nd.degree:
                return False, 0
            cnt = 1
            for ch in nd.children:
                if ch.key < nd.key:
                    return False, 0
                ok, sub_cnt = _check_tree(ch, nd)
                if not ok:
                    return False, 0
                cnt += sub_cnt
            return cnt == (1 << nd.degree), cnt

        for t in self.trees:
            if t.degree <= prev_deg:
                return False
            prev_deg = t.degree
            ok, c = _check_tree(t, None)
            if not ok:
                return False
            total += c
        return total == self._size


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pairing & Binomial Meldable Priority Queue Engine")
    ap.add_argument("--n", type=int, default=50)
    args = ap.parse_args()
    ph, bh = PairingHeap(), BinomialHeap()
    for i in range(args.n, 0, -1):
        ph.push(i, f"v{i}")
        bh.push(i, f"v{i}")
    print(json.dumps({"n": args.n, "pairing_min": ph.pop_min()[0], "binomial_min": bh.pop_min()[0],
                      "pairing_ok": ph.verify_invariants(), "binomial_ok": bh.verify_invariants()}))
