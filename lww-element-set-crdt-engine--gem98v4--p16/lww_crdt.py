#!/usr/bin/env python3
"""
P16: LWW-Element-Set (Last-Write-Wins) State-Based CRDT Engine
Batch: 20270101-gem-98v4 (gem98v4)
"""
import argparse
import random
import sys
import time
from typing import Any, Dict, Tuple


class LWWElementSet:
    """State-based LWW-Element-Set CRDT (Shapiro et al., 2011).
    Timestamps are (logical_time, replica_id) tuples for deterministic total ordering.
    Bias='add' breaks exact add/remove timestamp ties in favor of add; bias='remove' favors remove.
    """
    def __init__(self, replica_id: str = "r0", bias: str = "add"):
        if bias not in {"add", "remove"}:
            raise ValueError("bias must be 'add' or 'remove'")
        self.replica_id = replica_id
        self.bias = bias
        self.adds: Dict[Any, Tuple[int, str]] = {}
        self.removes: Dict[Any, Tuple[int, str]] = {}

    def add(self, elem: Any, ts: int, actor: str = None) -> None:
        stamp = (int(ts), actor if actor is not None else self.replica_id)
        prev = self.adds.get(elem)
        if prev is None or stamp > prev:
            self.adds[elem] = stamp

    def remove(self, elem: Any, ts: int, actor: str = None) -> None:
        stamp = (int(ts), actor if actor is not None else self.replica_id)
        prev = self.removes.get(elem)
        if prev is None or stamp > prev:
            self.removes[elem] = stamp

    def lookup(self, elem: Any) -> bool:
        a = self.adds.get(elem)
        if a is None:
            return False
        r = self.removes.get(elem)
        if r is None:
            return True
        return a >= r if self.bias == "add" else a > r

    def elements(self) -> set:
        return {e for e in self.adds if self.lookup(e)}

    def merge(self, other: "LWWElementSet") -> "LWWElementSet":
        if self.bias != other.bias:
            raise ValueError("Cannot merge LWWElementSets with different tie-break biases")
        for k, st in other.adds.items():
            if k not in self.adds or st > self.adds[k]:
                self.adds[k] = st
        for k, st in other.removes.items():
            if k not in self.removes or st > self.removes[k]:
                self.removes[k] = st
        return self

    def clone(self) -> "LWWElementSet":
        c = LWWElementSet(self.replica_id, self.bias)
        c.adds = dict(self.adds)
        c.removes = dict(self.removes)
        return c


def self_test() -> int:
    rng = random.Random(20270101)
    replicas = [LWWElementSet(f"node-{i}", bias="add") for i in range(5)]
    clock = 0
    for step in range(3000):
        op = rng.random()
        r = replicas[rng.randrange(5)]
        elem = f"k{rng.randrange(120)}"
        clock += rng.choice([0, 1, 1])  # include simultaneous timestamps!
        if op < 0.45:
            r.add(elem, clock)
        elif op < 0.80:
            r.remove(elem, clock)
        else:
            other = replicas[rng.randrange(5)]
            r.merge(other)

    # Verify algebraic semilattice laws (Idempotence, Commutativity, Associativity)
    a, b, c = replicas[0].clone(), replicas[1].clone(), replicas[2].clone()
    assert a.clone().merge(a).elements() == a.elements(), "Idempotence failed"
    assert a.clone().merge(b).elements() == b.clone().merge(a).elements(), "Commutativity failed"
    lhs = a.clone().merge(b).merge(c).elements()
    rhs = a.clone().merge(b.clone().merge(c)).elements()
    assert lhs == rhs, "Associativity failed"

    # Full convergence across all 5 replicas in arbitrary order
    t0 = time.perf_counter()
    for i in range(5):
        for j in range(5):
            replicas[i].merge(replicas[j])
    merge_ms = (time.perf_counter() - t0) * 1000.0
    ref = replicas[0].elements()
    for i in range(1, 5):
        assert replicas[i].elements() == ref, f"Replica {i} diverged"
    print(f"LWW-CRDT SELF-TEST PASS: fuzz=3000 steps, replicas=5, converged_size={len(ref)}, full_mesh_merge_ms={merge_ms:.3f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="LWW-Element-Set CRDT Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test())
