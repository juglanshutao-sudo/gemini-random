"""Exact Yajilin puzzle CSP solver and validator.

Rules:
1. Clue cells cannot be shaded and are not visited by the loop.
2. Each clue (count, dir) specifies the exact number of shaded cells in that direction.
3. No two shaded cells share an orthogonal edge.
4. All remaining unshaded, non-clue cells are visited by a single closed, non-branching orthogonal loop.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


@dataclass
class YajilinPuzzle:
    rows: int
    cols: int
    clues: Dict[Tuple[int, int], Tuple[int, str]]


def _ray_cells(puz: YajilinPuzzle, r: int, c: int, d: str) -> List[Tuple[int, int]]:
    dr, dc = DIRS[d]
    out = []
    nr, nc = r + dr, c + dc
    while 0 <= nr < puz.rows and 0 <= nc < puz.cols:
        if (nr, nc) not in puz.clues:
            out.append((nr, nc))
        nr += dr
        nc += dc
    return out


def _find_hamiltonian_cycle(cells: Set[Tuple[int, int]]) -> Optional[List[Tuple[int, int]]]:
    """Find a single closed orthogonal cycle visiting every cell in `cells` exactly once."""
    n = len(cells)
    if n < 4 or n % 2 != 0:
        return None
    adj = {}
    for r, c in cells:
        nbrs = [(r + dr, c + dc) for dr, dc in DIRS.values() if (r + dr, c + dc) in cells]
        if len(nbrs) < 2:
            return None
        adj[(r, c)] = nbrs
    # Connectedness check
    start = min(cells)
    seen = {start}
    stack = [start]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    if len(seen) != n:
        return None

    path = [start]
    visited = {start}

    def dfs(u: Tuple[int, int]) -> bool:
        if len(path) == n:
            return start in adj[u]
        # Warnsdorff-like ordering: prefer neighbors with fewer unvisited neighbors
        cands = [v for v in adj[u] if v not in visited]
        cands.sort(key=lambda v: sum(1 for w in adj[v] if w not in visited))
        for v in cands:
            visited.add(v)
            path.append(v)
            if dfs(v):
                return True
            path.pop()
            visited.remove(v)
        return False

    return path if dfs(start) else None


def solve_yajilin(puz: YajilinPuzzle) -> Optional[Tuple[Set[Tuple[int, int]], List[Tuple[int, int]]]]:
    """Backtracking CSP over shaded cells with clue-count & no-adjacency pruning + single-loop check."""
    free_cells = [(r, c) for r in range(puz.rows) for c in range(puz.cols) if (r, c) not in puz.clues]
    clue_rays = {pos: (_ray_cells(puz, pos[0], pos[1], d), cnt) for pos, (cnt, d) in puz.clues.items()}
    cell_to_clues: Dict[Tuple[int, int], List[Tuple[int, int]]] = {cell: [] for cell in free_cells}
    for cpos, (ray, _) in clue_rays.items():
        for rc in ray:
            cell_to_clues[rc].append(cpos)

    shaded: Set[Tuple[int, int]] = set()
    decided: Set[Tuple[int, int]] = set()

    def clues_consistent() -> bool:
        for cpos, (ray, target) in clue_rays.items():
            cur = sum(1 for rc in ray if rc in shaded)
            rem = sum(1 for rc in ray if rc not in decided)
            if cur > target or cur + rem < target:
                return False
        return True

    def backtrack(idx: int) -> Optional[Tuple[Set[Tuple[int, int]], List[Tuple[int, int]]]]:
        if idx == len(free_cells):
            if not clues_consistent():
                return None
            loop_cells = set(free_cells) - shaded
            cyc = _find_hamiltonian_cycle(loop_cells)
            if cyc is not None:
                return set(shaded), cyc
            return None

        cell = free_cells[idx]
        r, c = cell
        decided.add(cell)

        # Try unshaded first, then shaded (if no adjacent shaded)
        if clues_consistent():
            res = backtrack(idx + 1)
            if res is not None:
                return res

        has_adj_shaded = any((r + dr, c + dc) in shaded for dr, dc in DIRS.values())
        if not has_adj_shaded:
            shaded.add(cell)
            if clues_consistent():
                res = backtrack(idx + 1)
                if res is not None:
                    return res
            shaded.remove(cell)

        decided.remove(cell)
        return None

    return backtrack(0)


def validate_solution(puz: YajilinPuzzle, shaded: Set[Tuple[int, int]], loop: List[Tuple[int, int]]) -> bool:
    for cell in shaded:
        if cell in puz.clues:
            return False
        r, c = cell
        if any((r + dr, c + dc) in shaded for dr, dc in DIRS.values()):
            return False
    for (r, c), (cnt, d) in puz.clues.items():
        if sum(1 for rc in _ray_cells(puz, r, c, d) if rc in shaded) != cnt:
            return False
    expected_loop = {(r, c) for r in range(puz.rows) for c in range(puz.cols)} - set(puz.clues) - shaded
    if set(loop) != expected_loop or len(loop) != len(expected_loop):
        return False
    for i in range(len(loop)):
        r1, c1 = loop[i]
        r2, c2 = loop[(i + 1) % len(loop)]
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return False
    return True
