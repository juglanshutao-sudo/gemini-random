"""Futoshiki Latin-Square + Inequality CSP Solver (AC-3 Arc Consistency + MRV Backtracking)."""
from __future__ import annotations
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

Cell = Tuple[int, int]
Ineq = Tuple[Cell, Cell]  # (a, b) means grid[a] < grid[b]


def validate_futoshiki(n: int, grid: List[List[int]], ineqs: List[Ineq]) -> Tuple[bool, str]:
    target = set(range(1, n + 1))
    for r in range(n):
        if set(grid[r]) != target:
            return False, f"Row {r} violates Latin square"
    for c in range(n):
        if {grid[r][c] for r in range(n)} != target:
            return False, f"Col {c} violates Latin square"
    for (r1, c1), (r2, c2) in ineqs:
        if not (grid[r1][c1] < grid[r2][c2]):
            return False, f"Inequality ({r1},{c1}) < ({r2},{c2}) violated"
    return True, "OK"


def solve_futoshiki(n: int, givens: Dict[Cell, int], ineqs: List[Ineq]) -> Optional[List[List[int]]]:
    """Solve n x n Futoshiki puzzle via AC-3 propagation + MRV backtracking."""
    domains: Dict[Cell, Set[int]] = {(r, c): set(range(1, n + 1)) for r in range(n) for c in range(n)}
    for cell, val in givens.items():
        if not (1 <= val <= n):
            return None
        domains[cell] = {val}

    # Build inequality adjacency
    lt_nbrs: Dict[Cell, List[Cell]] = {(r, c): [] for r in range(n) for c in range(n)}
    gt_nbrs: Dict[Cell, List[Cell]] = {(r, c): [] for r in range(n) for c in range(n)}
    for a, b in ineqs:
        lt_nbrs[a].append(b)  # a < b
        gt_nbrs[b].append(a)  # b > a

    def propagate(dom: Dict[Cell, Set[int]]) -> bool:
        q = deque(dom.keys())
        while q:
            u = q.popleft()
            du = dom[u]
            if not du:
                return False
            # Inequality bounds: u < v => max(du) < max(dv) and min(dv) > min(du)
            min_u, max_u = min(du), max(du)
            for v in lt_nbrs[u]:
                new_v = {x for x in dom[v] if x > min_u}
                if len(new_v) < len(dom[v]):
                    dom[v] = new_v
                    if not new_v:
                        return False
                    q.append(v)
            for v in gt_nbrs[u]:
                new_v = {x for x in dom[v] if x < max_u}
                if len(new_v) < len(dom[v]):
                    dom[v] = new_v
                    if not new_v:
                        return False
                    q.append(v)
            # All-different singleton elimination in row & col
            if len(du) == 1:
                val = next(iter(du))
                r, c = u
                for k in range(n):
                    for peer in ((r, k), (k, c)):
                        if peer != u and val in dom[peer]:
                            dom[peer] = dom[peer] - {val}
                            if not dom[peer]:
                                return False
                            q.append(peer)
        return True

    def backtrack(dom: Dict[Cell, Set[int]]) -> Optional[List[List[int]]]:
        if not propagate(dom):
            return None
        unassigned = [cell for cell, vals in dom.items() if len(vals) > 1]
        if not unassigned:
            grid = [[next(iter(dom[(r, c)])) for c in range(n)] for r in range(n)]
            ok, _ = validate_futoshiki(n, grid, ineqs)
            return grid if ok else None
        # MRV heuristic
        var = min(unassigned, key=lambda cell: len(dom[cell]))
        for val in sorted(dom[var]):
            nxt = {k: set(v) for k, v in dom.items()}
            nxt[var] = {val}
            sol = backtrack(nxt)
            if sol is not None:
                return sol
        return None

    return backtrack(domains)
