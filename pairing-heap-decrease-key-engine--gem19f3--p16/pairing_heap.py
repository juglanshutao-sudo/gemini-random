#!/usr/bin/env python3
"""Fredman-Sedgewick-Sleator-Tarjan (1986) Pairing Heap Engine (V3: O(1) ownership/liveness guard & delete)."""
import argparse, json, random

class _OwnerToken:
    __slots__ = ("parent",)
    def __init__(self):
        self.parent = self
    def root(self):
        r = self
        while r.parent is not r:
            r.parent = r.parent.parent
            r = r.parent
        return r

class PHNode:
    __slots__ = ("key", "value", "child", "sibling", "prev", "_owner", "_alive")
    def __init__(self, key, value=None, owner=None):
        self.key = key
        self.value = value
        self.child = None
        self.sibling = None
        self.prev = None
        self._owner = owner
        self._alive = True

class PairingHeap:
    def __init__(self):
        self.root = None
        self._size = 0
        self.merges = 0
        self._token = _OwnerToken()

    def __len__(self):
        return self._size

    def __bool__(self):
        return self._size > 0

    def is_empty(self):
        return self.root is None

    def _validate_handle(self, node: PHNode):
        if not node._alive or node._owner is None or node._owner.root() is not self._token.root():
            raise ValueError("Node handle is popped or belongs to a different PairingHeap")

    def _link(self, a: PHNode, b: PHNode) -> PHNode:
        if a is None: return b
        if b is None: return a
        self.merges += 1
        if a.key <= b.key:
            b.prev = a
            b.sibling = a.child
            if a.child is not None:
                a.child.prev = b
            a.child = b
            a.prev = None
            a.sibling = None
            return a
        else:
            a.prev = b
            a.sibling = b.child
            if b.child is not None:
                b.child.prev = a
            b.child = a
            b.prev = None
            b.sibling = None
            return b

    def push(self, key, value=None) -> PHNode:
        node = PHNode(key, value, self._token)
        self.root = self._link(self.root, node)
        self._size += 1
        return node

    def peek(self):
        if self.root is None:
            raise IndexError("peek from empty PairingHeap")
        return (self.root.key, self.root.value)

    def _two_pass_merge(self, first: PHNode) -> PHNode:
        if first is None:
            return None
        pairs = []
        cur = first
        while cur is not None:
            a = cur
            b = cur.sibling
            nxt = b.sibling if b is not None else None
            a.prev = a.sibling = None
            if b is not None:
                b.prev = b.sibling = None
                pairs.append(self._link(a, b))
            else:
                pairs.append(a)
            cur = nxt
        res = pairs[-1]
        for i in range(len(pairs) - 2, -1, -1):
            res = self._link(pairs[i], res)
        res.prev = None
        res.sibling = None
        return res

    def pop_min(self):
        if self.root is None:
            raise IndexError("pop_min from empty PairingHeap")
        top = self.root
        first_child = top.child
        top.child = top.prev = top.sibling = None
        top._alive = False
        top._owner = None
        self.root = self._two_pass_merge(first_child)
        self._size -= 1
        return (top.key, top.value)

    def _cut(self, node: PHNode):
        p = node.prev
        if p is not None:
            if p.child is node:
                p.child = node.sibling
            else:
                p.sibling = node.sibling
        if node.sibling is not None:
            node.sibling.prev = p
        node.prev = None
        node.sibling = None

    def decrease_key(self, node: PHNode, new_key):
        self._validate_handle(node)
        if new_key > node.key:
            raise ValueError("new_key must be <= current key")
        node.key = new_key
        if node is self.root:
            return
        self._cut(node)
        self.root = self._link(self.root, node)

    def delete(self, node: PHNode):
        self._validate_handle(node)
        if node is self.root:
            return self.pop_min()
        self._cut(node)
        merged_children = self._two_pass_merge(node.child)
        node.child = None
        node._alive = False
        node._owner = None
        self.root = self._link(self.root, merged_children)
        self._size -= 1
        return (node.key, node.value)

    def meld(self, other: "PairingHeap"):
        if other is self:
            raise ValueError("Cannot meld heap with itself")
        self.root = self._link(self.root, other.root)
        self._size += other._size
        self.merges += other.merges
        other._token.root().parent = self._token.root()
        other._token = _OwnerToken()
        other.root = None
        other._size = 0

    def verify_invariants(self) -> int:
        if self.root is None:
            assert self._size == 0
            return 0
        assert self.root.prev is None and self.root.sibling is None
        count = 0
        stack = [self.root]
        while stack:
            u = stack.pop()
            assert u._alive and u._owner.root() is self._token.root()
            count += 1
            ch = u.child
            prev_expected = u
            while ch is not None:
                assert ch.prev is prev_expected, "Broken prev pointer"
                assert ch.key >= u.key, f"Heap order violated: child {ch.key} < parent {u.key}"
                stack.append(ch)
                prev_expected = ch
                ch = ch.sibling
        assert count == self._size, f"Size mismatch: {count} != {self._size}"
        return count

def run_self_test():
    rng = random.Random(202619)
    ph = PairingHeap()
    ref = {}
    handles = {}
    for i in range(600):
        k = rng.randint(100, 10000)
        handles[i] = ph.push(k, i)
        ref[i] = k
    ph.verify_invariants()
    for _ in range(300):
        i = rng.randrange(600)
        new_k = ref[i] - rng.randint(1, 50)
        ph.decrease_key(handles[i], new_k)
        ref[i] = new_k
    # Delete 50 arbitrary nodes
    for i in range(50):
        ph.delete(handles[i])
        del ref[i]
    ph.verify_invariants()
    # Meld with second heap + verify melded handles remain valid for decrease_key
    ph2 = PairingHeap()
    h2_sample = ph2.push(500, 600)
    ref[600] = 500
    for i in range(601, 750):
        k = rng.randint(1, 5000)
        ph2.push(k, i)
        ref[i] = k
    ph.meld(ph2)
    ph.decrease_key(h2_sample, 10)
    ref[600] = 10
    # Verify popped & foreign handles raise ValueError
    other = PairingHeap()
    foreign_h = other.push(99, 999)
    for bad_h in (handles[0], foreign_h):
        try:
            ph.decrease_key(bad_h, -1)
            raise AssertionError("Expected ValueError on stale/foreign handle")
        except ValueError:
            pass
    ph.verify_invariants()
    expected = sorted((k, i) for i, k in ref.items())
    got = []
    while not ph.is_empty():
        got.append(ph.pop_min())
    assert [k for k, _ in got] == [k for k, _ in expected]
    assert sorted(got) == expected
    print(json.dumps({"self_test": "PASS", "items": len(got), "total_merges": ph.merges, "ownership_and_delete_verified": True}))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    run_self_test()
