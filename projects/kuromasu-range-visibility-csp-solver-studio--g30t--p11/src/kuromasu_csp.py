"""Kuromasu ('Where is Black Cells?') CSP Solver with Orthogonal Visibility Propagation & White Connectivity Check."""
from collections import deque
from typing import Dict, List, Optional, Tuple

UNKNOWN, WHITE, BLACK = 0, 1, 2
DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def white_connected_possible(grid: List[List[int]]) -> bool:
    """Check that all non-black cells form a single connected component (necessary condition)."""
    if not grid or not grid[0]:
        return True
    R, C = len(grid), len(grid[0])
    start = None
    total_non_black = 0
    for r in range(R):
        for c in range(C):
            if grid[r][c] != BLACK:
                total_non_black += 1
                if start is None:
                    start = (r, c)
    if total_non_black == 0:
        return True
    q = deque([start])
    seen = {start}
    while q:
        r, c = q.popleft()
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and grid[nr][nc] != BLACK and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append((nr, nc))
    return len(seen) == total_non_black


def clue_bounds(grid: List[List[int]], r: int, c: int) -> Tuple[int, int]:
    """Return (min_guaranteed_visible, max_possible_visible) white cells from (r, c)."""
    R, C = len(grid), len(grid[0])
    min_v = 1
    max_v = 1
    for dr, dc in DIRS:
        # Guaranteed contiguous WHITE
        nr, nc = r + dr, c + dc
        while 0 <= nr < R and 0 <= nc < C and grid[nr][nc] == WHITE:
            min_v += 1
            nr += dr
            nc += dc
        # Maximum non-BLACK
        nr, nc = r + dr, c + dc
        while 0 <= nr < R and 0 <= nc < C and grid[nr][nc] != BLACK:
            max_v += 1
            nr += dr
            nc += dc
    return min_v, max_v


def propagate(grid: List[List[int]], clues: Dict[Tuple[int, int], int]) -> bool:
    R, C = len(grid), len(grid[0])
    changed = True
    while changed:
        changed = False
        # Rule 1: No two BLACK cells orthogonally adjacent
        for r in range(R):
            for c in range(C):
                if grid[r][c] == BLACK:
                    for dr, dc in DIRS:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < R and 0 <= nc < C:
                            if grid[nr][nc] == BLACK:
                                return False
                            if grid[nr][nc] == UNKNOWN:
                                grid[nr][nc] = WHITE
                                changed = True
        # Rule 2: Clue bounds & forced closures/extensions
        for (r, c), target in clues.items():
            if grid[r][c] == BLACK:
                return False
            if grid[r][c] == UNKNOWN:
                grid[r][c] = WHITE
                changed = True
            min_v, max_v = clue_bounds(grid, r, c)
            if min_v > target or max_v < target:
                return False
            if min_v == target:
                # Immediately cap each ray right after its contiguous WHITE run with BLACK
                for dr, dc in DIRS:
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < R and 0 <= nc < C and grid[nr][nc] == WHITE:
                        nr += dr
                        nc += dc
                    if 0 <= nr < R and 0 <= nc < C and grid[nr][nc] == UNKNOWN:
                        grid[nr][nc] = BLACK
                        changed = True
            elif max_v == target:
                # Every reachable non-black cell along rays must be WHITE
                for dr, dc in DIRS:
                    nr, nc = r + dr, c + dc
                    while 0 <= nr < R and 0 <= nc < C and grid[nr][nc] != BLACK:
                        if grid[nr][nc] == UNKNOWN:
                            grid[nr][nc] = WHITE
                            changed = True
                        nr += dr
                        nc += dc
        if not white_connected_possible(grid):
            return False
    return True


def solve_kuromasu(rows: int, cols: int, clues: Dict[Tuple[int, int], int], max_solutions: int = 2) -> List[List[List[int]]]:
    if rows <= 0 or cols <= 0:
        raise ValueError('Grid dimensions must be positive')
    for (r, c), v in clues.items():
        if not (0 <= r < rows and 0 <= c < cols) or v < 1:
            raise ValueError(f'Invalid clue at {(r, c)}: {v}')
    grid = [[UNKNOWN] * cols for _ in range(rows)]
    for (r, c) in clues:
        grid[r][c] = WHITE
    solutions: List[List[List[int]]] = []

    def backtrack(g: List[List[int]]):
        if len(solutions) >= max_solutions:
            return
        if not propagate(g, clues):
            return
        # Pick first unknown cell (prefer cells adjacent to clues)
        pick = None
        for (cr, cc) in clues:
            for dr, dc in DIRS:
                nr, nc = cr + dr, cc + dc
                while 0 <= nr < rows and 0 <= nc < cols and g[nr][nc] != BLACK:
                    if g[nr][nc] == UNKNOWN:
                        pick = (nr, nc)
                        break
                    nr += dr
                    nc += dc
                if pick:
                    break
            if pick:
                break
        if pick is None:
            for r in range(rows):
                for c in range(cols):
                    if g[r][c] == UNKNOWN:
                        pick = (r, c)
                        break
                if pick:
                    break
        if pick is None:
            solutions.append([row[:] for row in g])
            return
        pr, pc = pick
        for val in (BLACK, WHITE):
            g_copy = [row[:] for row in g]
            g_copy[pr][pc] = val
            backtrack(g_copy)

    backtrack(grid)
    return solutions


def verify_solution(grid: List[List[int]], clues: Dict[Tuple[int, int], int]) -> bool:
    R, C = len(grid), len(grid[0])
    for r in range(R):
        for c in range(C):
            if grid[r][c] not in (WHITE, BLACK):
                return False
            if grid[r][c] == BLACK:
                for dr, dc in DIRS:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < R and 0 <= nc < C and grid[nr][nc] == BLACK:
                        return False
    if not white_connected_possible(grid):
        return False
    for (r, c), target in clues.items():
        if grid[r][c] != WHITE:
            return False
        lo, hi = clue_bounds(grid, r, c)
        if lo != target or hi != target:
            return False
    return True
