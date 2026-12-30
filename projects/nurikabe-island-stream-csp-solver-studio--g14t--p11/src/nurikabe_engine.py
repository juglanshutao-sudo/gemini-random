"""Nurikabe (Nikoli island-and-sea) CSP solver, validator, and hint engine."""

from collections import deque
from typing import Dict, List, Optional, Set, Tuple

# State: 0 = unknown, 1 = white (island), 2 = black (sea)


def neighbors(r: int, c: int, rows: int, cols: int):
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            yield nr, nc


def has_2x2_black_pool(grid: List[List[int]]) -> bool:
    rows, cols = len(grid), len(grid[0])
    for r in range(rows - 1):
        for c in range(cols - 1):
            if grid[r][c] == 2 and grid[r + 1][c] == 2 and grid[r][c + 1] == 2 and grid[r + 1][c + 1] == 2:
                return True
    return False


def is_valid_solution(clues: Dict[Tuple[int, int], int], grid: List[List[int]]) -> Tuple[bool, str]:
    rows, cols = len(grid), len(grid[0])
    if any(grid[r][c] not in (1, 2) for r in range(rows) for c in range(cols)):
        return False, "Unassigned cells remain."
    if has_2x2_black_pool(grid):
        return False, "Contains forbidden 2x2 black sea pool."

    # Check all clues are white
    for (r, c) in clues:
        if grid[r][c] != 1:
            return False, f"Clue at ({r},{c}) is not white."

    # Check sea connectivity
    blacks = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 2]
    if blacks:
        vis = {blacks[0]}
        q = deque([blacks[0]])
        while q:
            r, c = q.popleft()
            for nr, nc in neighbors(r, c, rows, cols):
                if grid[nr][nc] == 2 and (nr, nc) not in vis:
                    vis.add((nr, nc))
                    q.append((nr, nc))
        if len(vis) != len(blacks):
            return False, "Black sea cells are not orthogonally connected."

    # Check every white connected component has exactly 1 clue matching its size
    vis_w = set()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 1 and (r, c) not in vis_w:
                comp = {(r, c)}
                q = deque([(r, c)])
                vis_w.add((r, c))
                while q:
                    cr, cc = q.popleft()
                    for nr, nc in neighbors(cr, cc, rows, cols):
                        if grid[nr][nc] == 1 and (nr, nc) not in vis_w:
                            vis_w.add((nr, nc))
                            comp.add((nr, nc))
                            q.append((nr, nc))
                comp_clues = [pos for pos in comp if pos in clues]
                if len(comp_clues) != 1:
                    return False, f"White island at ({r},{c}) has {len(comp_clues)} clues (expected 1)."
                if len(comp) != clues[comp_clues[0]]:
                    return False, f"Island size {len(comp)} != clue {clues[comp_clues[0]]}."
    return True, "Valid Nurikabe solution."


def _partial_consistent(rows: int, cols: int, clues: Dict[Tuple[int, int], int], grid: List[List[int]]) -> bool:
    if has_2x2_black_pool(grid):
        return False

    # Check sea reachability through non-white cells (0 or 2)
    blacks = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 2]
    if blacks:
        vis = {blacks[0]}
        q = deque([blacks[0]])
        while q:
            r, c = q.popleft()
            for nr, nc in neighbors(r, c, rows, cols):
                if grid[nr][nc] != 1 and (nr, nc) not in vis:
                    vis.add((nr, nc))
                    q.append((nr, nc))
        if any(b not in vis for b in blacks):
            return False

    # Check white components don't merge 2 clues or exceed clue size
    vis_w = set()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 1 and (r, c) not in vis_w:
                comp = {(r, c)}
                q = deque([(r, c)])
                vis_w.add((r, c))
                while q:
                    cr, cc = q.popleft()
                    for nr, nc in neighbors(cr, cc, rows, cols):
                        if grid[nr][nc] == 1 and (nr, nc) not in vis_w:
                            vis_w.add((nr, nc))
                            comp.add((nr, nc))
                            q.append((nr, nc))
                comp_clues = [pos for pos in comp if pos in clues]
                if len(comp_clues) > 1:
                    return False
                if len(comp_clues) == 1:
                    target = clues[comp_clues[0]]
                    if len(comp) > target:
                        return False
                    # Check if island can still grow to target via unknowns
                    if len(comp) < target:
                        # BFS over cells that are white in comp or unknown not adjacent to another clue's island
                        can_reach = set(comp)
                        rq = deque(comp)
                        while rq and len(can_reach) < target:
                            cr, cc = rq.popleft()
                            for nr, nc in neighbors(cr, cc, rows, cols):
                                if (nr, nc) not in can_reach and grid[nr][nc] != 2:
                                    can_reach.add((nr, nc))
                                    rq.append((nr, nc))
                        if len(can_reach) < target:
                            return False
    return True


def solve_nurikabe(rows: int, cols: int, clues: Dict[Tuple[int, int], int], limit: int = 2) -> List[List[List[int]]]:
    grid = [[0] * cols for _ in range(rows)]
    for (r, c), val in clues.items():
        grid[r][c] = 1
        if val == 1:
            for nr, nc in neighbors(r, c, rows, cols):
                if (nr, nc) in clues:
                    return []
                grid[nr][nc] = 2

    # Cells adjacent to two distinct clues must be black
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 0:
                adj_clues = [(nr, nc) for nr, nc in neighbors(r, c, rows, cols) if (nr, nc) in clues]
                if len(adj_clues) >= 2:
                    grid[r][c] = 2

    # Unreachable cells (Manhattan distance > clue-1 from all clues) must be black
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 0:
                if all(abs(r - cr) + abs(c - cc) >= val for (cr, cc), val in clues.items()):
                    grid[r][c] = 2

    solutions = []

    def backtrack():
        if len(solutions) >= limit:
            return
        if not _partial_consistent(rows, cols, clues, grid):
            return
        # Pick unknown cell adjacent to a clue/white or black cell first
        pick = None
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == 0:
                    if pick is None:
                        pick = (r, c)
                    if any(grid[nr][nc] != 0 for nr, nc in neighbors(r, c, rows, cols)):
                        pick = (r, c)
                        break
            if pick is not None and any(grid[nr][nc] != 0 for nr, nc in neighbors(pick[0], pick[1], rows, cols)):
                break
        if pick is None:
            ok, _ = is_valid_solution(clues, grid)
            if ok:
                solutions.append([row[:] for row in grid])
            return
        r, c = pick
        for val in (2, 1):
            grid[r][c] = val
            backtrack()
            if len(solutions) >= limit:
                grid[r][c] = 0
                return
        grid[r][c] = 0

    backtrack()
    return solutions


def get_hint(rows: int, cols: int, clues: Dict[Tuple[int, int], int], current_grid: List[List[int]]) -> Optional[Tuple[int, int, int, str]]:
    sols = solve_nurikabe(rows, cols, clues, limit=1)
    if not sols:
        return None
    sol = sols[0]
    for r in range(rows):
        for c in range(cols):
            if current_grid[r][c] != sol[r][c]:
                label = "Island (White)" if sol[r][c] == 1 else "Sea (Black)"
                return (r, c, sol[r][c], f"Cell ({r+1},{c+1}) should be {label}.")
    return None
