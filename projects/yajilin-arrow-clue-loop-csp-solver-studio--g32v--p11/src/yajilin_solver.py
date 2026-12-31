"""Exact Yajilin puzzle CSP solver and strict validator (V2 Hardened)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}


@dataclass
class YajilinPuzzle:
    rows: int
    cols: int
    clues: Dict[Tuple[int, int], Tuple[int, str]]

    def __post_init__(self):
        if self.rows < 2 or self.cols < 2:
            raise ValueError("Grid must be at least 2x2")
        for (r, c), (cnt, d) in self.clues.items():
            if not (0 <= r < self.rows and 0 <= c < self.cols):
                raise ValueError(f"Clue ({r},{c}) out of bounds")
            if cnt < 0 or d not in DIRS:
                raise ValueError(f"Invalid clue {(cnt, d)}")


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
    n = len(cells)
    if n < 4 or n % 2 != 0:
        return None
    adj = {}
    for r, c in cells:
        nbrs = [(r + dr, c + dc) for dr, dc in DIRS.values() if (r + dr, c + dc) in cells]
        if len(nbrs) < 2:
            return None
        adj[(r, c)] = nbrs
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
    free_cells = [(r, c) for r in range(puz.rows) for c in range(puz.cols) if (r, c) not in puz.clues]
    clue_rays = {pos: (_ray_cells(puz, pos[0], pos[1], d), cnt) for pos, (cnt, d) in puz.clues.items()}
    cell_to_clues: Dict[Tuple[int, int], List[Tuple[int, int]]] = {cell: [] for cell in free_cells}
    for cpos, (ray, _) in clue_rays.items():
        for rc in ray:
            cell_to_clues[rc].append(cpos)

    shaded: Set[Tuple[int, int]] = set()
    decided: Set[Tuple[int, int]] = set()

    def clues_ok_for(cell: Tuple[int, int]) -> bool:
        for cpos in cell_to_clues[cell]:
            ray, target = clue_rays[cpos]
            cur = sum(1 for rc in ray if rc in shaded)
            rem = sum(1 for rc in ray if rc not in decided)
            if cur > target or cur + rem < target:
                return False
        return True

    def all_clues_ok() -> bool:
        for ray, target in clue_rays.values():
            if sum(1 for rc in ray if rc in shaded) != target:
                return False
        return True

    def backtrack(idx: int) -> Optional[Tuple[Set[Tuple[int, int]], List[Tuple[int, int]]]]:
        if idx == len(free_cells):
            if not all_clues_ok():
                return None
            loop_cells = set(free_cells) - shaded
            cyc = _find_hamiltonian_cycle(loop_cells)
            return (set(shaded), cyc) if cyc is not None else None

        cell = free_cells[idx]
        r, c = cell
        decided.add(cell)

        if clues_ok_for(cell):
            res = backtrack(idx + 1)
            if res is not None:
                return res

        if not any((r + dr, c + dc) in shaded for dr, dc in DIRS.values()):
            shaded.add(cell)
            if clues_ok_for(cell):
                res = backtrack(idx + 1)
                if res is not None:
                    return res
            shaded.remove(cell)

        decided.remove(cell)
        return None

    return backtrack(0)


def validate_solution(puz: YajilinPuzzle, shaded: Set[Tuple[int, int]], loop: List[Tuple[int, int]]) -> bool:
    for r, c in shaded:
        if not (0 <= r < puz.rows and 0 <= c < puz.cols):
            return False
        if (r, c) in puz.clues:
            return False
        if any((r + dr, c + dc) in shaded for dr, dc in DIRS.values()):
            return False
    for (r, c), (cnt, d) in puz.clues.items():
        if sum(1 for rc in _ray_cells(puz, r, c, d) if rc in shaded) != cnt:
            return False
    expected_loop = {(r, c) for r in range(puz.rows) for c in range(puz.cols)} - set(puz.clues) - shaded
    if len(loop) < 4 or set(loop) != expected_loop or len(loop) != len(expected_loop):
        return False
    for i in range(len(loop)):
        r1, c1 = loop[i]
        r2, c2 = loop[(i + 1) % len(loop)]
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return False
    return True
