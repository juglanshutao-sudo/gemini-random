"""Norinori exact validator & backtracking CSP solver (V2: grid dimension validation)."""
from __future__ import annotations
import argparse
from collections import deque
from typing import Dict, List, Optional, Tuple


def _check_rect(grid: List[List[int]]) -> Tuple[bool, int, int]:
    if not grid or not grid[0]:
        return False, 0, 0
    w = len(grid[0])
    if any(len(row) != w for row in grid):
        return False, 0, 0
    return True, len(grid), w


def validate_norinori(regions: List[List[int]], shaded: List[List[int]]) -> Tuple[bool, str]:
    ok_r, H, W = _check_rect(regions)
    ok_s, Hs, Ws = _check_rect(shaded)
    if not ok_r or not ok_s or H != Hs or W != Ws:
        return False, "Grid must be non-empty rectangular and matching dimensions"
    reg_counts: Dict[int, int] = {}
    for r in range(H):
        for c in range(W):
            reg = regions[r][c]
            reg_counts.setdefault(reg, 0)
            if shaded[r][c]:
                reg_counts[reg] += 1
    for reg, cnt in reg_counts.items():
        if cnt != 2:
            return False, f"Region {reg} has {cnt} shaded cells (expected 2)"
    visited = [[False] * W for _ in range(H)]
    for r in range(H):
        for c in range(W):
            if shaded[r][c] and not visited[r][c]:
                q = deque([(r, c)])
                visited[r][c] = True
                size = 0
                while q:
                    cr, cc = q.popleft()
                    size += 1
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < H and 0 <= nc < W and shaded[nr][nc] and not visited[nr][nc]:
                            visited[nr][nc] = True
                            q.append((nr, nc))
                if size != 2:
                    return False, f"Shaded component at ({r},{c}) has size {size} (expected 2)"
    return True, "Valid Norinori solution"


def solve_norinori(regions: List[List[int]], max_nodes: int = 100000) -> Optional[List[List[int]]]:
    ok_r, H, W = _check_rect(regions)
    if not ok_r:
        raise ValueError("regions must be a non-empty rectangular 2D grid")
    reg_cells: Dict[int, List[Tuple[int, int]]] = {}
    for r in range(H):
        for c in range(W):
            reg_cells.setdefault(regions[r][c], []).append((r, c))
    shaded = [[0] * W for _ in range(H)]
    assigned = [[False] * W for _ in range(H)]
    cells = [(r, c) for r in range(H) for c in range(W)]
    nodes = [0]

    def feasible() -> bool:
        for clist in reg_cells.values():
            s = sum(1 for r, c in clist if shaded[r][c])
            u = sum(1 for r, c in clist if not assigned[r][c])
            if s > 2 or s + u < 2:
                return False
        for r in range(H):
            for c in range(W):
                if shaded[r][c]:
                    adj_s = adj_u = 0
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < H and 0 <= nc < W:
                            if shaded[nr][nc]:
                                adj_s += 1
                            elif not assigned[nr][nc]:
                                adj_u += 1
                    if adj_s > 1 or adj_s + adj_u < 1:
                        return False
        return True

    def dfs(idx: int) -> bool:
        nodes[0] += 1
        if nodes[0] > max_nodes:
            return False
        if idx == len(cells):
            ok, _ = validate_norinori(regions, shaded)
            return ok
        r, c = cells[idx]
        assigned[r][c] = True
        for val in (1, 0):
            shaded[r][c] = val
            if feasible() and dfs(idx + 1):
                return True
        shaded[r][c] = 0
        assigned[r][c] = False
        return False

    return shaded if dfs(0) else None


PRESETS: Dict[str, List[List[int]]] = {
    "classic_4x4": [[0, 0, 1, 1], [0, 0, 1, 1], [2, 2, 3, 3], [2, 2, 3, 3]],
    "quad_4x4": [[0, 0, 0, 1], [0, 2, 1, 1], [2, 2, 3, 1], [2, 3, 3, 3]],
}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Norinori Exact CSP Solver")
    ap.add_argument("--preset", choices=list(PRESETS.keys()), default="classic_4x4")
    args = ap.parse_args()
    sol = solve_norinori(PRESETS[args.preset])
    if sol:
        for row in sol:
            print(row)
