#!/usr/bin/env python3
"""
P16: Okasaki (1997) Persistent Braun Tree Flexible Array Engine
Batch: 20270102-gem-107e4 (gem107e4)
All operations are purely functional (persistent, immutable nodes):
  - lookup(i): O(log n)
  - update(i, val): O(log n)
  - add_lo(val) / rem_lo(): O(log n)
  - add_hi(n, val) / rem_hi(n): O(log n)
  - size(): O(log^2 n) using Okasaki's diff algorithm
"""
from dataclasses import dataclass
import random
import time
from typing import Any, Optional, Tuple


@dataclass(frozen=True, slots=True)
class Node:
    val: Any
    left: Optional["Node"] = None
    right: Optional["Node"] = None


def _diff(t: Optional[Node], m: int) -> int:
    """Returns size(t) - m assuming size(t) in {m, m+1}."""
    if m == 0:
        return 0 if t is None else 1
    assert t is not None
    if m % 2 == 1:
        return _diff(t.left, (m - 1) // 2)
    return _diff(t.right, (m - 2) // 2)


def size(t: Optional[Node]) -> int:
    if t is None:
        return 0
    m = size(t.right)
    return 1 + 2 * m + _diff(t.left, m)


def lookup(t: Optional[Node], idx: int) -> Any:
    if t is None or idx < 0:
        raise IndexError("BraunTree index out of range")
    if idx == 0:
        return t.val
    if idx % 2 == 1:
        return lookup(t.left, (idx - 1) // 2)
    return lookup(t.right, (idx - 2) // 2)


def update(t: Optional[Node], idx: int, val: Any) -> Node:
    if t is None or idx < 0:
        raise IndexError("BraunTree index out of range")
    if idx == 0:
        return Node(val, t.left, t.right)
    if idx % 2 == 1:
        return Node(t.val, update(t.left, (idx - 1) // 2, val), t.right)
    return Node(t.val, t.left, update(t.right, (idx - 2) // 2, val))


def add_lo(t: Optional[Node], val: Any) -> Node:
    if t is None:
        return Node(val)
    return Node(val, add_lo(t.right, t.val), t.left)


def _merge_braun(left: Optional[Node], right: Optional[Node]) -> Optional[Node]:
    if left is None:
        return None
    return Node(left.val, right, _merge_braun(left.left, left.right))


def rem_lo(t: Optional[Node]) -> Tuple[Any, Optional[Node]]:
    if t is None:
        raise IndexError("rem_lo from empty BraunTree")
    return t.val, _merge_braun(t.left, t.right)


def add_hi(t: Optional[Node], n: int, val: Any) -> Node:
    if n < 0:
        raise ValueError('add_hi size n must be non-negative')
    if n == 0:
        return Node(val)
    if t is None:
        raise ValueError('add_hi received None tree with n > 0')
    if n % 2 == 1:
        return Node(t.val, add_hi(t.left, n // 2, val), t.right)
    return Node(t.val, t.left, add_hi(t.right, (n - 1) // 2, val))


def rem_hi(t: Optional[Node], n: int) -> Tuple[Any, Optional[Node]]:
    if n <= 0 or t is None:
        raise IndexError("rem_hi from empty BraunTree")
    if n == 1:
        return t.val, None
    if n % 2 == 0:
        v, nl = rem_hi(t.left, n // 2)
        return v, Node(t.val, nl, t.right)
    v, nr = rem_hi(t.right, (n - 1) // 2)
    return v, Node(t.val, t.left, nr)


def to_list(t: Optional[Node]) -> list:
    n = size(t)
    return [lookup(t, i) for i in range(n)]


def self_test() -> int:
    rng = random.Random(107016)
    tree = None
    ref = []
    snapshots = []
    for step in range(3000):
        op = rng.random()
        if op < 0.25 or not ref:
            v = rng.randint(-10000, 10000)
            tree = add_lo(tree, v)
            ref.insert(0, v)
        elif op < 0.50:
            v = rng.randint(-10000, 10000)
            tree = add_hi(tree, len(ref), v)
            ref.append(v)
        elif op < 0.68:
            v, tree = rem_lo(tree)
            assert v == ref.pop(0)
        elif op < 0.84:
            v, tree = rem_hi(tree, len(ref))
            assert v == ref.pop()
        else:
            idx = rng.randrange(len(ref))
            nv = rng.randint(-10000, 10000)
            tree = update(tree, idx, nv)
            ref[idx] = nv
        if step % 300 == 0:
            assert size(tree) == len(ref)
            assert to_list(tree) == ref
            snapshots.append((tree, list(ref)))
    # Verify persistence of all historical snapshots
    for snap_t, snap_r in snapshots:
        assert to_list(snap_t) == snap_r

    # Microbenchmark: 5000 add_hi + 5000 lookup
    t0 = time.perf_counter()
    bt = None
    for i in range(5000):
        bt = add_hi(bt, i, i)
    t1 = time.perf_counter()
    s = sum(lookup(bt, i) for i in range(5000))
    t2 = time.perf_counter()
    assert s == 5000 * 4999 // 2 and size(bt) == 5000
    print(f"BRAUN TREE SELF-TEST PASS: fuzz=3000 steps, snapshots={len(snapshots)}, "
          f"build_5k_ms={(t1-t0)*1000:.2f}, lookup_5k_ms={(t2-t1)*1000:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(self_test())
