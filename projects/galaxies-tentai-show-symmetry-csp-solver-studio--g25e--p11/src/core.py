"""Tentai Show (Spiral Galaxies) 180-degree rotational symmetry CSP solver and validator."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class GalaxyPuzzle:
    name: str
    rows: int
    cols: int
    # Centers stored in doubled integer coordinates (2*r_c, 2*c_c) where cell (r,c) has center (2*r+1, 2*c+1)
    # Wait: using 0-indexed cell centers: cell (r, c) has coordinates (r, c).
    # 180-degree symmetric partner of (r, c) around center (cr2/2, cc2/2) is (cr2 - r, cc2 - c).
    centers: Tuple[Tuple[int, int], ...]


def symmetric_cell(r: int, c: int, center: Tuple[int, int]) -> Tuple[int, int]:
    """Return 180-degree rotated partner cell around doubled-coordinate center (cr2, cc2)."""
    return center[0] - r, center[1] - c


def validate_solution(puzzle: GalaxyPuzzle, grid: List[List[int]]) -> Tuple[bool, str]:
    """Verify full coverage, 180-degree rotational symmetry, center ownership, and orthogonal connectivity."""
    if len(grid) != puzzle.rows or any(len(row) != puzzle.cols for row in grid):
        return False, "Grid dimensions do not match puzzle."

    num_g = len(puzzle.centers)
    cells_by_g: Dict[int, Set[Tuple[int, int]]] = {g: set() for g in range(num_g)}

    for r in range(puzzle.rows):
        for c in range(puzzle.cols):
            g = grid[r][c]
            if not (0 <= g < num_g):
                return False, f"Invalid galaxy id {g} at ({r}, {c})."
            cells_by_g[g].add((r, c))

    for g, center in enumerate(puzzle.centers):
        cells = cells_by_g[g]
        if not cells:
            return False, f"Galaxy {g} has no assigned cells."

        # Check all cells immediately touching center belong to galaxy g
        cr2, cc2 = center
        r_opts = {cr2 // 2} if cr2 % 2 == 0 else {cr2 // 2, cr2 // 2 + 1}
        c_opts = {cc2 // 2} if cc2 % 2 == 0 else {cc2 // 2, cc2 // 2 + 1}
        for r0 in r_opts:
            for c0 in c_opts:
                if (r0, c0) not in cells:
                    return False, f"Center-covering cell ({r0},{c0}) does not belong to galaxy {g}."

        # Check 180-degree symmetry
        for r, c in cells:
            pr, pc = symmetric_cell(r, c, center)
            if (pr, pc) not in cells:
                return False, f"Symmetry violation in galaxy {g}: ({r},{c}) lacks partner ({pr},{pc})."

        # Check orthogonal connectivity
        start = next(iter(cells))
        q = deque([start])
        seen = {start}
        while q:
            cr, cc = q.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = (cr + dr, cc + dc)
                if nb in cells and nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        if len(seen) != len(cells):
            return False, f"Galaxy {g} is not orthogonally connected."

    return True, "Valid Tentai Show solution."


def solve_galaxies(puzzle: GalaxyPuzzle, max_solutions: int = 2) -> List[List[List[int]]]:
    """Solve a Tentai Show puzzle using CSP backtracking with symmetry pairing & connectivity pruning."""
    rows, cols = puzzle.rows, puzzle.cols
    num_g = len(puzzle.centers)
    grid = [[-1] * cols for _ in range(rows)]

    # Initialize forced center-covering cells
    for g, (cr2, cc2) in enumerate(puzzle.centers):
        r_opts = [cr2 // 2] if cr2 % 2 == 0 else [cr2 // 2, cr2 // 2 + 1]
        c_opts = [cc2 // 2] if cc2 % 2 == 0 else [cc2 // 2, cc2 // 2 + 1]
        for r0 in r_opts:
            for c0 in c_opts:
                if not (0 <= r0 < rows and 0 <= c0 < cols):
                    return []
                if grid[r0][c0] not in (-1, g):
                    return []
                grid[r0][c0] = g

    # Precompute static valid candidate galaxies for each cell (symmetric partner must be in bounds)
    static_dom: List[List[List[int]]] = [[[] for _ in range(cols)] for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != -1:
                static_dom[r][c] = [grid[r][c]]
                continue
            for g, center in enumerate(puzzle.centers):
                pr, pc = symmetric_cell(r, c, center)
                if 0 <= pr < rows and 0 <= pc < cols and grid[pr][pc] in (-1, g):
                    static_dom[r][c].append(g)

    solutions: List[List[List[int]]] = []

    def can_reach_center(g: int) -> bool:
        """Verify all assigned cells of galaxy g can connect to its center via g or unassigned cells."""
        cr2, cc2 = puzzle.centers[g]
        start = (cr2 // 2, cc2 // 2)
        if grid[start[0]][start[1]] != g:
            return False
        q = deque([start])
        seen = {start}
        while q:
            r, c = q.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in seen:
                    val = grid[nr][nc]
                    if val == g or (val == -1 and g in static_dom[nr][nc]):
                        seen.add((nr, nc))
                        q.append((nr, nc))
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == g and (r, c) not in seen:
                    return False
        return True

    def backtrack() -> None:
        if len(solutions) >= max_solutions:
            return

        # MRV heuristic: pick unassigned cell with fewest currently legal symmetric assignments
        best_cell: Optional[Tuple[int, int]] = None
        best_opts: Optional[List[int]] = None

        for r in range(rows):
            for c in range(cols):
                if grid[r][c] != -1:
                    continue
                opts = []
                for g in static_dom[r][c]:
                    pr, pc = symmetric_cell(r, c, puzzle.centers[g])
                    if grid[pr][pc] == -1 or (pr == r and pc == c):
                        opts.append(g)
                if not opts:
                    return
                if best_opts is None or len(opts) < len(best_opts):
                    best_opts = opts
                    best_cell = (r, c)
                    if len(best_opts) == 1:
                        break
            if best_opts is not None and len(best_opts) == 1:
                break

        if best_cell is None:
            ok, _ = validate_solution(puzzle, grid)
            if ok:
                solutions.append([row[:] for row in grid])
            return

        r, c = best_cell
        assert best_opts is not None
        for g in best_opts:
            pr, pc = symmetric_cell(r, c, puzzle.centers[g])
            grid[r][c] = g
            grid[pr][pc] = g
            if can_reach_center(g):
                backtrack()
            grid[r][c] = -1
            grid[pr][pc] = -1
            if len(solutions) >= max_solutions:
                return

    backtrack()
    return solutions


BUILTIN_PUZZLES: List[GalaxyPuzzle] = [
    GalaxyPuzzle(
        name="4x4 Starter Quartet",
        rows=4,
        cols=4,
        centers=((1, 1), (1, 5), (5, 1), (5, 5)),
    ),
    GalaxyPuzzle(
        name="5x5 Spiral Cross",
        rows=5,
        cols=5,
        centers=((4, 4), (0, 3), (3, 8), (8, 5), (5, 0)),
    ),
    GalaxyPuzzle(
        name="6x6 Nebulae",
        rows=6,
        cols=6,
        centers=((1, 2), (2, 7), (3, 10), (5, 2), (9, 1), (8, 7), (9, 10), (9, 4)),
    ),
]
