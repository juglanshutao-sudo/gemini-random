"""Nikoli Shakashaka exact white-rectangle polygon validator & backtracking CSP solver (V2).

Cell states:
  0 = empty white square
  1 = NW black triangle (white SE half-cell)
  2 = NE black triangle (white SW half-cell)
  3 = SE black triangle (white NW half-cell)
  4 = SW black triangle (white NE half-cell)
  -1 = unnumbered black cell; 10..14 = black clue cell (clue = val - 10).
"""
from __future__ import annotations
import argparse
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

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


def _white_sides(val: int) -> Set[str]:
    if is_black(val):
        return set()
    if val == EMPTY:
        return {"N", "S", "E", "W"}
    return {NW: {"S", "E"}, NE: {"S", "W"}, SE: {"N", "W"}, SW: {"N", "E"}}[val]


def check_all_white_regions_exact_rectangles(grid: List[List[int]]) -> Tuple[bool, str]:
    """Exact geometric verification that every connected white region is a solid rectangle
    (either axis-aligned or 45-degree rotated).

    Each cell (r, c) is subdivided into 4 corner triangles around its center, or equivalently
    we verify:
      1) Orthogonal edge compatibility: a white cell's white edge cannot touch a triangle's
         black leg? Actually it CAN form a boundary ONLY for axis-aligned rectangles, NOT for
         a rotated rectangle! More generally, we flood-fill the 2-subpixel white region in
         doubled coordinates (2r, 2c) using exact 45-degree polygon boundary tracing:
         every connected white component must match EITHER:
           (a) an axis-aligned solid rectangle of EMPTY cells (no triangles in component), OR
           (b) a 45-degree rotated solid rectangle bounded by {NW, NE, SE, SW} triangles along
               its 4 diagonal edges and EMPTY cells strictly in its interior!
    """
    H, W = len(grid), len(grid[0])
    # Build connectivity between white cells across shared WHITE orthogonal edges
    visited = [[False] * W for _ in range(H)]
    opp = {"N": "S", "S": "N", "E": "W", "W": "E"}
    deltas = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}

    for r in range(H):
        for c in range(W):
            if visited[r][c] or is_black(grid[r][c]):
                continue
            # Flood-fill connected white component via shared white sides
            comp: List[Tuple[int, int]] = []
            q = deque([(r, c)])
            visited[r][c] = True
            while q:
                cr, cc = q.popleft()
                comp.append((cr, cc))
                ws = _white_sides(grid[cr][cc])
                for d in ws:
                    dr, dc = deltas[d]
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < H and 0 <= nc < W and not visited[nr][nc] and not is_black(grid[nr][nc]):
                        if opp[d] in _white_sides(grid[nr][nc]):
                            visited[nr][nc] = True
                            q.append((nr, nc))

            # Classify component:
            vals = {grid[cr][cc] for cr, cc in comp}
            comp_set = set(comp)
            if vals == {EMPTY}:
                # Must be an exact axis-aligned solid rectangle
                rs = [cr for cr, _ in comp]
                cs = [cc for _, cc in comp]
                r0, r1, c0, c1 = min(rs), max(rs), min(cs), max(cs)
                if len(comp) != (r1 - r0 + 1) * (c1 - c0 + 1):
                    return False, f"Axis-aligned white region at ({r0},{c0}) is not a solid rectangle"
                # Also ensure no external white edge leaks into a non-member? Already covered by BFS.
            else:
                # Must be an exact 45-degree rotated rectangle in (u=r+c, v=r-c) coordinates!
                # For a rotated rectangle:
                #   NW triangles lie on the top-left diagonal: u = u_min
                #   SE triangles lie on the bottom-right diagonal: u = u_max
                #   NE triangles lie on the top-right diagonal: v = v_min
                #   SW triangles lie on the bottom-left diagonal: v = v_max
                # Every cell (r, c) inside the rotated rectangle satisfies:
                #   u_min <= r+c <= u_max and v_min <= r-c <= v_max
                # Specifically:
                #   - (r+c == u_min and v_min <= r-c <= v_max) -> NW (1)
                #   - (r+c == u_max and v_min <= r-c <= v_max) -> SE (3)
                #   - (r-c == v_min and u_min <= r+c <= u_max) -> NE (2)
                #   - (r-c == v_max and u_min <= r+c <= u_max) -> SW (4)
                #   - strictly interior (u_min < r+c < u_max and v_min < r-c < v_max) -> EMPTY (0)
                # Notice corners (e.g. u==u_min and v==v_min) have parity: u_min + v_min is ODD for valid lattice diamond!
                nws = [(cr, cc) for cr, cc in comp if grid[cr][cc] == NW]
                nes = [(cr, cc) for cr, cc in comp if grid[cr][cc] == NE]
                ses = [(cr, cc) for cr, cc in comp if grid[cr][cc] == SE]
                sws = [(cr, cc) for cr, cc in comp if grid[cr][cc] == SW]
                if not (nws and nes and ses and sws):
                    return False, f"Rotated white region near ({r},{c}) missing one of the 4 diagonal triangle borders"
                u_min = min(cr + cc for cr, cc in nws)
                u_max = max(cr + cc for cr, cc in ses)
                v_min = min(cr - cc for cr, cc in nes)
                v_max = max(cr - cc for cr, cc in sws)
                if not (all(cr + cc == u_min for cr, cc in nws) and
                        all(cr + cc == u_max for cr, cc in ses) and
                        all(cr - cc == v_min for cr, cc in nes) and
                        all(cr - cc == v_max for cr, cc in sws)):
                    return False, f"Diagonal borders not collinear in rotated region near ({r},{c})"
                if u_min >= u_max or v_min >= v_max:
                    return False, f"Degenerate rotated region near ({r},{c})"
                # Check exact expected cell set for this (u_min, u_max, v_min, v_max) rotated rectangle
                expected: Dict[Tuple[int, int], int] = {}
                for u in range(u_min, u_max + 1):
                    for v in range(v_min, v_max + 1):
                        if (u + v) % 2 != 0:
                            continue
                        cr = (u + v) // 2
                        cc = (u - v) // 2
                        on_u_min, on_u_max = (u == u_min), (u == u_max)
                        on_v_min, on_v_max = (v == v_min), (v == v_max)
                        if (on_u_min or on_u_max) and (on_v_min or on_v_max):
                            # Two diagonal boundaries cannot share the same integer cell
                            return False, f"Invalid corner parity in rotated region near ({r},{c})"
                        if on_u_min:
                            expected[(cr, cc)] = NW
                        elif on_u_max:
                            expected[(cr, cc)] = SE
                        elif on_v_min:
                            expected[(cr, cc)] = NE
                        elif on_v_max:
                            expected[(cr, cc)] = SW
                        else:
                            expected[(cr, cc)] = EMPTY
                if comp_set != set(expected.keys()):
                    return False, f"Rotated white region near ({r},{c}) has extra or missing cells"
                for (cr, cc), exp_v in expected.items():
                    if grid[cr][cc] != exp_v:
                        return False, f"Cell ({cr},{cc}) expected state {exp_v}, got {grid[cr][cc]}"
    return True, "Valid Shakashaka solution"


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
    return check_all_white_regions_exact_rectangles(sol)


def solve_shakashaka(puzzle: List[List[int]], max_nodes: int = 120000) -> Optional[List[List[int]]]:
    """Backtracking CSP solver with clue pruning + rotated-edge compatibility + exact rectangle validation."""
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

    def local_edge_feasible(r: int, c: int) -> bool:
        """Prune impossible triangle borders (e.g., a triangle's white side facing a black cell or board edge)."""
        v = grid[r][c]
        if v in (NW, NE, SE, SW):
            for d, (dr, dc) in (("N", (-1, 0)), ("S", (1, 0)), ("E", (0, 1)), ("W", (0, -1))):
                if d in _white_sides(v):
                    nr, nc = r + dr, c + dc
                    if nr < 0 or nr >= H or nc < 0 or nc >= W or is_black(grid[nr][nc]):
                        return False
                    if assigned[nr][nc]:
                        opp = {"N": "S", "S": "N", "E": "W", "W": "E"}[d]
                        if opp not in _white_sides(grid[nr][nc]):
                            return False
        else:
            # EMPTY cell cannot have an assigned neighbor triangle whose white side doesn't face it? No, black side of triangle CAN border EMPTY.
            # But if neighbor triangle's white side faces (r,c), it's fine (EMPTY has all 4 white sides).
            pass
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
            if local_edge_feasible(r, c) and clues_feasible():
                if dfs(idx + 1):
                    return True
        grid[r][c] = EMPTY
        assigned[r][c] = False
        return False

    return grid if dfs(0) else None


PRESETS: Dict[str, List[List[int]]] = {
    "diamond_4x4": [
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [0, 11, 0, 0],
        [0, -1, 0, 0],
    ],
    "dual_diamond_4x4": [
        [11, 0, 0, 11],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [11, 0, 0, 11],
    ],
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Shakashaka Exact CSP Solver")
    ap.add_argument("--preset", choices=list(PRESETS.keys()), default="dual_diamond_4x4")
    args = ap.parse_args()
    sol = solve_shakashaka(PRESETS[args.preset])
    if sol:
        for row in sol:
            print(row)
    else:
        print("No solution found.")
