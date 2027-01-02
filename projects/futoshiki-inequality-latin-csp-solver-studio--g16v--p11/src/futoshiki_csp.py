"""Futoshiki Inequality Latin Square CSP Solver (AC-3 + MRV Backtracking, V2)."""
from __future__ import annotations
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

Cell = Tuple[int, int]
Ineq = Tuple[Cell, Cell]


def validate_futoshiki(n: int, grid: List[List[int]], ineqs: List[Ineq]) -> Tuple[bool, str]:
    if n <= 0:
        return False, "Grid size n must be positive."
    if len(grid) != n or any(len(row) != n for row in grid):
        return False, f"Grid dimensions must be {n}x{n}."
    expected = set(range(1, n + 1))
    for r in range(n):
        if set(grid[r]) != expected:
            return False, f"Row {r} violates Latin square."
    for c in range(n):
        if {grid[r][c] for r in range(n)} != expected:
            return False, f"Col {c} violates Latin square."
    for (r1, c1), (r2, c2) in ineqs:
        if not (0 <= r1 < n and 0 <= c1 < n and 0 <= r2 < n and 0 <= c2 < n):
            return False, f"Inequality coordinates out of bounds: {(r1, c1)} < {(r2, c2)}."
        if not (grid[r1][c1] < grid[r2][c2]):
            return False, f"Inequality violated: ({r1},{c1}) < ({r2},{c2})."
    return True, "OK"


def solve_futoshiki(
    n: int, givens: Dict[Cell, int], ineqs: List[Ineq]
) -> Tuple[Optional[List[List[int]]], Dict[str, int]]:
    if n <= 0:
        raise ValueError("n must be positive.")
    domains: Dict[Cell, Set[int]] = {(r, c): set(range(1, n + 1)) for r in range(n) for c in range(n)}
    for cell, val in givens.items():
        if cell not in domains or not (1 <= val <= n):
            return None, {"nodes": 0, "ac3_prunes": 0}
        domains[cell] = {val}
    for a, b in ineqs:
        if a not in domains or b not in domains or a == b:
            return None, {"nodes": 0, "ac3_prunes": 0}

    lt_out: Dict[Cell, List[Cell]] = {(r, c): [] for r in range(n) for c in range(n)}
    gt_out: Dict[Cell, List[Cell]] = {(r, c): [] for r in range(n) for c in range(n)}
    for a, b in ineqs:
        lt_out[a].append(b)
        gt_out[b].append(a)

    stats = {"nodes": 0, "ac3_prunes": 0}

    def ac3(doms: Dict[Cell, Set[int]]) -> bool:
        q = deque(doms.keys())
        while q:
            cell = q.popleft()
            d_c = doms[cell]
            if not d_c:
                return False
            if len(d_c) == 1:
                val = next(iter(d_c))
                r, c = cell
                for k in range(n):
                    for peer in ((r, k), (k, c)):
                        if peer != cell and val in doms[peer]:
                            doms[peer].remove(val)
                            stats["ac3_prunes"] += 1
                            if not doms[peer]:
                                return False
                            q.append(peer)
            mn, mx = min(d_c), max(d_c)
            for b in lt_out[cell]:
                rem = {v for v in doms[b] if v <= mn}
                if rem:
                    doms[b] -= rem
                    stats["ac3_prunes"] += len(rem)
                    if not doms[b]:
                        return False
                    q.append(b)
            for a in gt_out[cell]:
                rem = {v for v in doms[a] if v >= mx}
                if rem:
                    doms[a] -= rem
                    stats["ac3_prunes"] += len(rem)
                    if not doms[a]:
                        return False
                    q.append(a)
        return True

    def backtrack(doms: Dict[Cell, Set[int]]) -> Optional[Dict[Cell, Set[int]]]:
        stats["nodes"] += 1
        if not ac3(doms):
            return None
        unassigned = [c for c, d in doms.items() if len(d) > 1]
        if not unassigned:
            return doms
        cell = min(unassigned, key=lambda c: len(doms[c]))
        for val in sorted(doms[cell]):
            nxt = {k: set(v) for k, v in doms.items()}
            nxt[cell] = {val}
            res = backtrack(nxt)
            if res is not None:
                return res
        return None

    sol = backtrack(domains)
    if sol is None:
        return None, stats
    grid = [[next(iter(sol[(r, c)])) for c in range(n)] for r in range(n)]
    return grid, stats
