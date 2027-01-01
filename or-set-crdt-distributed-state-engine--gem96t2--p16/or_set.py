#!/usr/bin/env python3
"""
P16: Observed-Remove Set (OR-Set) Conflict-Free Replicated Data Type (CRDT) Engine
Batch: 20270101-gem-96t2 (gem96t2)
Implements Shapiro et al. (2011) add-wins OR-Set with unique dot tags (replica_id, seq),
state-based & delta-based merge, and full internal-state join-semilattice verification.
"""
import argparse
import random
import sys
import time


class ORSet:
    def __init__(self, replica_id: str):
        self.replica_id = replica_id
        self._seq = 0
        self.adds: dict = {}          # elem -> set of (replica_id, seq) dots
        self.tombstones: set = set()  # set of removed dots

    def add(self, elem) -> tuple:
        self._seq += 1
        dot = (self.replica_id, self._seq)
        self.adds.setdefault(elem, set()).add(dot)
        return dot

    def delta_add(self, elem) -> dict:
        dot = self.add(elem)
        return {"adds": {elem: {dot}}, "tombstones": set()}

    def remove(self, elem) -> set:
        observed = set(self.adds.get(elem, set())) - self.tombstones
        self.tombstones.update(observed)
        return observed

    def delta_remove(self, elem) -> dict:
        observed = self.remove(elem)
        return {"adds": {}, "tombstones": set(observed)}

    def lookup(self, elem) -> bool:
        return bool(self.adds.get(elem, set()) - self.tombstones)

    def elements(self) -> frozenset:
        return frozenset(e for e, dots in self.adds.items() if dots - self.tombstones)

    def state_tuple(self) -> tuple:
        norm_adds = frozenset((e, frozenset(dots)) for e, dots in self.adds.items() if dots)
        return (norm_adds, frozenset(self.tombstones))

    def merge(self, other: "ORSet") -> None:
        for e, dots in other.adds.items():
            self.adds.setdefault(e, set()).update(dots)
        self.tombstones.update(other.tombstones)

    def merge_delta(self, delta: dict) -> None:
        for e, dots in delta.get("adds", {}).items():
            self.adds.setdefault(e, set()).update(dots)
        self.tombstones.update(delta.get("tombstones", set()))

    def clone(self, new_id: str = None) -> "ORSet":
        c = ORSet(new_id or self.replica_id)
        c._seq = self._seq
        c.adds = {e: set(dots) for e, dots in self.adds.items()}
        c.tombstones = set(self.tombstones)
        return c


def join_states(a: ORSet, b: ORSet) -> ORSet:
    res = a.clone("tmp")
    res.merge(b)
    return res


def self_test() -> int:
    # 1. Add-wins concurrent conflict test (state-based + delta-based)
    r1, r2 = ORSet("A"), ORSet("B")
    d1 = r1.delta_add("milk")
    r2.merge_delta(d1)
    assert r2.lookup("milk")
    # Concurrent: r1 removes milk while r2 concurrently re-adds milk via deltas
    d_rem = r1.delta_remove("milk")
    d_add = r2.delta_add("milk")
    r1.merge_delta(d_add)
    r2.merge_delta(d_rem)
    assert r1.elements() == r2.elements() == frozenset({"milk"}), "Add-wins violated!"
    assert r1.state_tuple() == r2.state_tuple(), "Delta convergence internal state mismatch!"

    # 2. 3,000-step multi-replica fuzz test with partitions + full internal-state semilattice axioms
    rng = random.Random(20270101)
    replicas = [ORSet(f"R{i}") for i in range(4)]
    keys = [f"k{i}" for i in range(25)]
    for step in range(3000):
        op = rng.random()
        rep = rng.choice(replicas)
        if op < 0.45:
            rep.add(rng.choice(keys))
        elif op < 0.75:
            rep.remove(rng.choice(keys))
        else:
            src = rng.choice(replicas)
            rep.merge(src)
        if step % 300 == 0:
            a, b, c = replicas[0], replicas[1], replicas[2]
            # Full internal-state (adds, tombstones) join-semilattice laws:
            assert join_states(a, b).state_tuple() == join_states(b, a).state_tuple()
            assert join_states(join_states(a, b), c).state_tuple() == join_states(a, join_states(b, c)).state_tuple()
            assert join_states(a, a).state_tuple() == a.state_tuple()

    # Final full gossip convergence across all 4 replicas
    for i in range(4):
        for j in range(4):
            replicas[i].merge(replicas[j])
    ref_state = replicas[0].state_tuple()
    ref_elems = replicas[0].elements()
    for rep in replicas[1:]:
        assert rep.state_tuple() == ref_state, "Strong eventual consistency (internal state) violated!"

    # 3. Micro-benchmark: 2,000 adds + 1,000 removes + merge
    t0 = time.perf_counter()
    b1, b2 = ORSet("B1"), ORSet("B2")
    for i in range(2000):
        b1.add(i % 500)
        b2.add((i + 250) % 500)
    for i in range(500):
        b1.remove(i)
    b1.merge(b2)
    b2.merge(b1)
    ms = (time.perf_counter() - t0) * 1000.0
    assert b1.state_tuple() == b2.state_tuple()
    print(f"OR-SET CRDT SELF-TEST PASS: fuzz=3000 steps, delta_ok=True, full_semilattice_ok=True, converged_size={len(ref_elems)}, bench_4k_ops_merge_ms={ms:.2f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="OR-Set CRDT Engine")
    ap.add_argument("--self-test", action="store_true", help="Run OR-Set CRDT unit, delta, and semilattice fuzz tests")
    args = ap.parse_args()
    if args.self_test or len(sys.argv) == 1:
        sys.exit(self_test())
    ap.print_help()
    sys.exit(0)
