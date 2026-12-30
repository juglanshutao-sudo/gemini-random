#!/usr/bin/env python3
"""
Rollback Disjoint Set Union (DSU) with Online Bipartite-Conflict Parity Tracking.
Supports O(log n) union-by-rank without path compression, O(1) snapshot/rollback,
connected component counting, component sizes, and exact odd-cycle (bipartiteness) tracking.
"""

from __future__ import annotations

import argparse
import random
import sys
from collections import deque
from typing import List, Tuple


class RollbackBipartiteDSU:
    """Persistent-stack Rollback DSU tracking connectivity and 2-colorability."""

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self.n = n
        self.parent: List[int] = list(range(n))
        self.rank: List[int] = [0] * n
        self.size: List[int] = [1] * n
        # parity[x] = XOR color difference between x and parent[x] (0=same, 1=different)
        self.parity: List[int] = [0] * n
        self.components: int = n
        self.odd_cycle_count: int = 0
        # History stack entries: (child, old_parent, old_root_rank, old_root_size, merged, added_conflict)
        self._history: List[Tuple[int, int, int, int, bool, bool]] = []

    def _validate(self, x: int) -> None:
        if not (0 <= x < self.n):
            raise IndexError(f"Vertex {x} out of range [0, {self.n})")

    def find_with_parity(self, x: int) -> Tuple[int, int]:
        """Return (root, parity_to_root) in O(log n) without path compression."""
        self._validate(x)
        p = 0
        while self.parent[x] != x:
            p ^= self.parity[x]
            x = self.parent[x]
        return x, p

    def find(self, x: int) -> int:
        return self.find_with_parity(x)[0]

    def connected(self, u: int, v: int) -> bool:
        return self.find(u) == self.find(v)

    def component_size(self, x: int) -> int:
        return self.size[self.find(x)]

    def is_bipartite(self) -> bool:
        return self.odd_cycle_count == 0

    def snapshot(self) -> int:
        """Return current operation stack depth for later rollback."""
        return len(self._history)

    def add_edge(self, u: int, v: int) -> bool:
        """
        Add an undirected edge (u, v) requiring u and v to have opposite colors.
        Returns True if the graph remains bipartite after this edge, False if an odd cycle exists.
        """
        ru, pu = self.find_with_parity(u)
        rv, pv = self.find_with_parity(v)

        if ru == rv:
            conflict = (pu ^ pv) == 0  # Same color => odd cycle!
            if conflict:
                self.odd_cycle_count += 1
            self._history.append((-1, -1, 0, 0, False, conflict))
            return self.odd_cycle_count == 0

        # Union by rank: attach lower-rank root under higher-rank root
        if self.rank[ru] < self.rank[rv]:
            ru, rv = rv, ru
            pu, pv = pv, pu

        old_rank = self.rank[ru]
        old_size = self.size[ru]
        self.parent[rv] = ru
        # We need color(u) ^ color(v) == 1 => pu ^ parity[rv] ^ pv == 1
        self.parity[rv] = pu ^ pv ^ 1
        self.size[ru] += self.size[rv]
        if self.rank[ru] == self.rank[rv]:
            self.rank[ru] += 1
        self.components -= 1
        self._history.append((rv, ru, old_rank, old_size, True, False))
        return self.odd_cycle_count == 0

    def rollback(self, target_snapshot: int) -> None:
        """Roll back state strictly to target_snapshot in O(delta_ops)."""
        if not (0 <= target_snapshot <= len(self._history)):
            raise ValueError(f"Invalid snapshot {target_snapshot} (current depth {len(self._history)})")
        while len(self._history) > target_snapshot:
            child, root, old_rank, old_size, merged, added_conflict = self._history.pop()
            if added_conflict:
                self.odd_cycle_count -= 1
            if merged:
                self.parent[child] = child
                self.parity[child] = 0
                self.rank[root] = old_rank
                self.size[root] = old_size
                self.components += 1


def _brute_oracle(n: int, edges: List[Tuple[int, int]]) -> Tuple[int, bool, List[int]]:
    """Exact BFS reference oracle returning (components, is_bipartite, comp_id_per_node)."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    comp = [-1] * n
    color = [-1] * n
    cid = 0
    bipartite = True
    for i in range(n):
        if comp[i] != -1:
            continue
        q = deque([i])
        comp[i] = cid
        color[i] = 0
        while q:
            u = q.popleft()
            for w in adj[u]:
                if comp[w] == -1:
                    comp[w] = cid
                    color[w] = color[u] ^ 1
                    q.append(w)
                elif color[w] == color[u]:
                    bipartite = False
        cid += 1
    return cid, bipartite, comp


def run_self_test() -> int:
    rng = random.Random(20261230)
    n = 24
    dsu = RollbackBipartiteDSU(n)
    edges: List[Tuple[int, int]] = []
    snapshots: List[Tuple[int, int]] = []  # (dsu_snap, edge_len)

    # 2,000 randomized add_edge / snapshot / rollback operations verified against BFS oracle
    for step in range(2000):
        op = rng.random()
        if op < 0.55 or len(edges) == 0:
            u = rng.randrange(n)
            v = rng.randrange(n)
            if rng.random() < 0.35:
                snapshots.append((dsu.snapshot(), len(edges)))
            dsu.add_edge(u, v)
            edges.append((u, v))
        elif op < 0.85 and snapshots:
            idx = rng.randrange(len(snapshots))
            snap, elen = snapshots[idx]
            snapshots = snapshots[:idx]
            dsu.rollback(snap)
            edges = edges[:elen]
        else:
            # Roll back 1 step
            if len(edges) > 0:
                target = len(edges) - 1
                snapshots = [(s, el) for (s, el) in snapshots if el <= target]
                dsu.rollback(target)
                edges.pop()

        # Verify every 10th step (and final step) against exact BFS oracle
        if step % 10 == 0 or step == 1999:
            o_comp, o_bip, o_cid = _brute_oracle(n, edges)
            assert dsu.components == o_comp, f"Step {step}: comp mismatch {dsu.components} vs {o_comp}"
            assert dsu.is_bipartite() == o_bip, f"Step {step}: bipartite mismatch {dsu.is_bipartite()} vs {o_bip}"
            for a in range(0, n, 3):
                for b in range(a + 1, n, 5):
                    assert dsu.connected(a, b) == (o_cid[a] == o_cid[b]), f"Connectivity mismatch ({a},{b})"

    # Final rollback to empty graph
    dsu.rollback(0)
    assert dsu.components == n and dsu.is_bipartite() and dsu.snapshot() == 0
    for i in range(n):
        assert dsu.component_size(i) == 1 and dsu.parent[i] == i and dsu.parity[i] == 0

    print("[PASS] rollback_dsu self-test passed (2,000-op randomized add/snapshot/rollback differential test vs BFS oracle).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Rollback DSU with Online Bipartite-Conflict Parity Tracking.")
    parser.add_argument("--self-test", action="store_true", help="Run 2,000-op differential verification test")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    print("Run with --self-test to execute the 2,000-operation differential verification suite.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
