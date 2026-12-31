"""Star Battle Region & Non-Adjacent Backtracking CSP Solver (V2 hardened)."""
from __future__ import annotations
from typing import List, Optional


def _chk_int_no_bool(v, name: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"{name} must be int (not bool)")
    return v


def verify_solution(regions: List[List[int]], grid: List[List[int]], stars_per_unit: int = 1) -> bool:
    try:
        stars_per_unit = _chk_int_no_bool(stars_per_unit, "stars_per_unit")
    except ValueError:
        return False
    if stars_per_unit < 1:
        return False
    n = len(regions)
    if n == 0 or len(grid) != n:
        return False
    for r in range(n):
        if len(regions[r]) != n or len(grid[r]) != n:
            return False
    reg_counts = {}
    reg_ids = set()
    for r in range(n):
        for c in range(n):
            v = grid[r][c]
            if isinstance(v, bool) or not isinstance(v, int) or v not in (0, 1):
                return False
            rid = regions[r][c]
            if isinstance(rid, bool) or not isinstance(rid, int):
                return False
            reg_ids.add(rid)
            reg_counts[rid] = reg_counts.get(rid, 0) + v
    if len(reg_ids) != n:
        return False
    for r in range(n):
        if sum(grid[r]) != stars_per_unit:
            return False
    for c in range(n):
        if sum(grid[r][c] for r in range(n)) != stars_per_unit:
            return False
    if any(cnt != stars_per_unit for cnt in reg_counts.values()):
        return False
    for r in range(n):
        for c in range(n):
            if grid[r][c] == 1:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 1:
                            return False
    return True


def solve_starbattle(regions: List[List[int]], stars_per_unit: int = 1) -> Optional[List[List[int]]]:
    stars_per_unit = _chk_int_no_bool(stars_per_unit, "stars_per_unit")
    if stars_per_unit < 1:
        raise ValueError("stars_per_unit must be >= 1")
    n = len(regions)
    if n == 0 or any(len(row) != n for row in regions):
        raise ValueError("regions must be non-empty square matrix")
    reg_ids = sorted({c for row in regions for c in row})
    if len(reg_ids) != n:
        raise ValueError("number of distinct regions must equal n")
    grid = [[0] * n for _ in range(n)]
    col_cnt = [0] * n
    reg_cnt = {rid: 0 for rid in reg_ids}

    def can_place(r: int, c: int) -> bool:
        if col_cnt[c] >= stars_per_unit or reg_cnt[regions[r][c]] >= stars_per_unit:
            return False
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 1:
                    return False
        return True

    def backtrack(r: int, c_start: int, placed_in_row: int) -> bool:
        if r == n:
            return all(v == stars_per_unit for v in col_cnt) and all(v == stars_per_unit for v in reg_cnt.values())
        if placed_in_row == stars_per_unit:
            return backtrack(r + 1, 0, 0)
        rem_needed = stars_per_unit - placed_in_row
        if n - c_start < rem_needed:
            return False
        for c in range(c_start, n):
            if can_place(r, c):
                grid[r][c] = 1
                col_cnt[c] += 1
                reg_cnt[regions[r][c]] += 1
                if backtrack(r, c + 2, placed_in_row + 1):
                    return True
                grid[r][c] = 0
                col_cnt[c] -= 1
                reg_cnt[regions[r][c]] -= 1
        return False

    return grid if backtrack(0, 0, 0) else None
