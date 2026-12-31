"""Pairing Heap & Binomial Heap Meldable Priority Queue Engine with Decrease-Key & Invariant Verifier."""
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


class PairingHeap:
    """Two-pass Pairing Heap supporting O(1) insert/meld and O(log N) amortized delete_min."""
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
        node = PairingNode(key=key, val=val)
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
        out = (self.root.key, self.root.val)
        children: List[PairingNode] = []
        cur = self.root.child
        while cur is not None:
            nxt = cur.sibling
            cur.sibling = None
            cur.prev = None
            children.append(cur)
            cur = nxt
        self._size -= 1
        if not children:
            self.root = None
            return out
        # Two-pass pairing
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
        if new_key > node.key:
            raise ValueError("new_key must be <= current key")
        node.key = new_key
        if node is self.root:
            return
        # Cut node from its parent/sibling list
        if node.prev is not None:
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
        count = 0
        def _walk(nd: Optional[PairingNode]) -> bool:
            nonlocal count
            if nd is None:
                return True
            count += 1
            ch = nd.child
            while ch is not None:
                if ch.key < nd.key or not _walk(ch):
                    return False
                ch = ch.sibling
            return True
        return _walk(self.root) and count == self._size


@dataclass
class BinomialNode:
    key: Any
    val: Any = None
    degree: int = 0
    children: List["BinomialNode"] = field(default_factory=list)


class BinomialHeap:
    """Strict Binomial Heap supporting O(log N) meld, insert, and pop_min."""
    def __init__(self) -> None:
        self.trees: List[BinomialNode] = []
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _merge_trees(a: BinomialNode, b: BinomialNode) -> BinomialNode:
        if b.key < a.key:
            a, b = b, a
        a.children.append(b)
        a.degree += 1
        return a

    def _consolidate(self, combined: List[BinomialNode]) -> None:
        by_deg: dict[int, BinomialNode] = {}
        for t in combined:
            while t.degree in by_deg:
                other = by_deg.pop(t.degree)
                t = self._merge_trees(t, other)
            by_deg[t.degree] = t
        self.trees = [by_deg[d] for d in sorted(by_deg)]

    def push(self, key: Any, val: Any = None) -> None:
        self._consolidate(self.trees + [BinomialNode(key=key, val=val)])
        self._size += 1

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
        self._consolidate(self.trees + min_node.children)
        self._size -= 1
        return min_node.key, min_node.val


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pairing & Binomial Meldable Priority Queue Engine")
    ap.add_argument("--n", type=int, default=50)
    args = ap.parse_args()
    ph, bh = PairingHeap(), BinomialHeap()
    for i in range(args.n, 0, -1):
        ph.push(i, f"v{i}")
        bh.push(i, f"v{i}")
    print(json.dumps({"n": args.n, "pairing_min": ph.pop_min()[0], "binomial_min": bh.pop_min()[0], "invariants": ph.verify_invariants()}))
