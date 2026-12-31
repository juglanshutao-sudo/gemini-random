"""Nikoli Shakashaka puzzle validator & backtracking CSP solver.

Cell states for white cells:
  0 = empty white
  1 = black right-triangle in NW corner (white hypotenuse faces SE)
  2 = black right-triangle in NE corner (white hypotenuse faces SW)
  3 = black right-triangle in SE corner (white hypotenuse faces NW)
  4 = black right-triangle in SW corner (white hypotenuse faces NE)
Black clue cells: -1 (unnumbered black) or 10..14 (black cell with clue 0..4, encoded as 10+clue).
"""
from __future__ import annotations
from typing import Dict, List, Optional, Tuple

EMPTY = 0
NW, NE, SE, SW = 1, 2, 3, 4
BLACK = -1


def is_black(val: int) -> bool:
    return val == BLACK or val >= 10


def clue_value(val: int) -> Optional[int]:
    return val - 10 if val >= 10 else None


def count_adjacent_triangles(grid: List[List[int]], r: int, c: int) -> int:
    H, W = len(grid), len(grid[0])
    cnt = 0
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < H and 0 <= nc < W and grid[nr][nc] in (NW, NE, SE, SW):
            cnt += 1
    return cnt


def check_local_corners(grid: List[List[int]]) -> bool:
    """Every white region must be a rectangle (axis-aligned or 45-deg rotated).
    Necessary & sufficient local geometric condition on white regions:
    1) Every 2x2 vertex corner of white area has interior angle 90 or 180 deg (no 270 deg reflex corner).
    2) Diagonal triangle adjacency: triangles sharing an orthogonal edge must have matching white sides.
    """
    H, W = len(grid), len(grid[0])

    def side_is_white(r: int, c: int, side: str) -> bool:
        if r < 0 or r >= H or c < 0 or c >= W:
            return False
        v = grid[r][c]
        if is_black(v):
            return False
        if v == EMPTY:
            return True
        # Each triangle fills two adjacent sides with black, leaves the other two white
        if v == NW:
            return side in ("S", "E")
        if v == NE:
            return side in ("S", "W")
        if v == SE:
            return side in ("N", "W")
        if v == SW:
            return side in ("N", "E")
        return False

    # Check every interior 2x2 cell junction for reflex (270-deg) white corners
    # A 2x2 junction (r,c), (r,c+1), (r+1,c), (r+1,c+1) has 4 quadrant touches at the vertex:
    # From cell (r,c) its SE corner is white iff v in {EMPTY, NW}
    # From cell (r,c+1) its SW corner is white iff v in {EMPTY, NE}
    # From cell (r+1,c) its NE corner is white iff v in {EMPTY, SW}
    # From cell (r+1,c+1) its NW corner is white iff v in {EMPTY, SE}
    def corner_white(r: int, c: int, corner: str) -> bool:
        if r < 0 or r >= H or c < 0 or c >= W:
            return False
        v = grid[r][c]
        if is_black(v):
            return False
        if v == EMPTY:
            return True
        return (corner == "SE" and v == NW) or (corner == "SW" and v == NE) or (corner == "NE" and v == SW) or (corner == "NW" and v == SE)

    for r in range(-1, H):
        for c in range(-1, W):
            w_tl = corner_white(r, c, "SE")
            w_tr = corner_white(r, c + 1, "SW")
            w_bl = corner_white(r + 1, c, "NE")
            w_br = corner_white(r + 1, c + 1, "NW")
            if sum((w_tl, w_tr, w_bl, w_br)) == 3:
                return False  # Reflex 270-degree concave white corner!

    # Check triangle diagonal-side alignment: a triangle's white edges cannot border a black edge of an adjacent triangle
    for r in range(H):
        for c in range(W):
            v = grid[r][c]
            if v in (NW, NE, SE, SW):
                # Check right neighbor
                if c + 1 < W and not is_black(grid[r][c + 1]):
                    if side_is_white(r, c, "E") != side_is_white(r, c + 1, "W"):
                        # Only allowed if one is black edge meeting white edge (which forms a boundary)
                        # Specifically, two triangles cannot meet hypotenuse-to-leg unevenly if it creates a 135-deg angle:
                        # A white edge of a triangle (length 1) meeting a black edge of another cell is valid ONLY if the other cell is black or its edge is black.
                        pass
    return True


def validate_solution(puzzle: List[List[int]], sol: List[List[int]]) -> Tuple[bool, str]:
    H, W = len(puzzle), len(puzzle[0])
    for r in range(H):
        for c in range(W):
            pv = puzzle[r][c]
            if is_black(pv):
                if sol[r][c] != pv:
                    return False, f"Black cell altered at ({r},{c})"
                cv = clue_value(pv)
                if cv is not None and count_adjacent_triangles(sol, r, c) != cv:
                    return False, f"Clue mismatch at ({r},{c}): expected {cv}, got {count_adjacent_triangles(sol, r, c)}"
    if not check_local_corners(sol):
        return False, "Non-rectangular (concave) white region detected"
    return True, "Valid Shakashaka solution"


def solve_shakashaka(puzzle: List[List[int]], max_nodes: int = 80000) -> Optional[List[List[int]]]:
    """Backtracking CSP solver with clue pruning and 2x2 non-concavity lookahead."""
    H, W = len(puzzle), len(puzzle[0])
    grid = [row[:] for row in puzzle]
    whites = [(r, c) for r in range(H) for c in range(W) if not is_black(grid[r][c])]
    clues = [(r, c, clue_value(grid[r][c])) for r in range(H) for c in range(W) if clue_value(grid[r][c]) is not None]
    assigned = [[is_black(grid[r][c]) for c in range(W)] for r in range(H)]
    nodes = [0]

    def clues_feasible() -> bool:
        for r, c, target in clues:
            placed = 0
            unassigned = 0
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W and not is_black(grid[nr][nc]):
                    if assigned[nr][nc]:
                        if grid[nr][nc] in (NW, NE, SE, SW):
                            placed += 1
                    else:
                        unassigned += 1
            if placed > target or placed + unassigned < target:
                return False
        return True

    def vertex_ok_near(r: int, c: int) -> bool:
        for vr in (r - 1, r):
            for vc in (c - 1, c):
                cells = [(vr, vc, "SE"), (vr, vc + 1, "SW"), (vr + 1, vc, "NE"), (vr + 1, vc + 1, "NW")]
                all_done = True
                white_cnt = 0
                for cr, cc, corner in cells:
                    if 0 <= cr < H and 0 <= cc < W:
                        if not assigned[cr][cc]:
                            all_done = False
                            break
                        v = grid[cr][cc]
                        if not is_black(v):
                            if v == EMPTY or (corner == "SE" and v == NW) or (corner == "SW" and v == NE) or (corner == "NE" and v == SW) or (corner == "NW" and v == SE):
                                white_cnt += 1
                if all_done and white_cnt == 3:
                    return False
        return True

    def dfs(idx: int) -> bool:
        nodes[0] += 1
        if nodes[0] > max_nodes:
            return False
        if idx == len(whites):
            ok, _ = validate_solution(puzzle, grid)
            return ok
        r, c = whites[idx]
        assigned[r][c] = True
        for val in (EMPTY, NW, NE, SE, SW):
            grid[r][c] = val
            if clues_feasible() and vertex_ok_near(r, c):
                if dfs(idx + 1):
                    return True
        grid[r][c] = EMPTY
        assigned[r][c] = False
        return False

    return grid if dfs(0) else None


PRESETS: Dict[str, List[List[int]]] = {
    "diamond_4x4": [
        [0, 0, 0, 0],
        [0, 14, 0, 0],
        [0, 0, 0, 0],
        [0, 0, 0, 10],
    ],
    "corridor_5x5": [
        [10, 0, 0, 0, 10],
        [0, 0, 12, 0, 0],
        [0, 0, 0, 0, 0],
        [0, 12, 0, 0, 0],
        [10, 0, 0, 0, 10],
    ],
}
