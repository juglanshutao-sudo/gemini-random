"""Star Battle (1-star & 2-star) Region + Row/Col + 8-Neighbor CSP Solver (V2 Hardened)."""
from __future__ import annotations

from typing import List, Tuple


class StarBattleSolver:
    def __init__(self, regions: List[List[int]], stars_per_unit: int = 1) -> None:
        if not regions or not regions[0]:
            raise ValueError("regions must be non-empty square grid")
        if stars_per_unit < 1:
            raise ValueError("stars_per_unit must be >= 1")
        self.n = len(regions)
        self.regions = regions
        self.k = stars_per_unit
        self.region_cells: List[List[Tuple[int, int]]] = [[] for _ in range(self.n)]
        for r in range(self.n):
            if len(regions[r]) != self.n:
                raise ValueError("Grid must be square")
            for c in range(self.n):
                rid = regions[r][c]
                if not (0 <= rid < self.n):
                    raise ValueError(f"Region id {rid} out of range [0, {self.n - 1}]")
                self.region_cells[rid].append((r, c))

    def solve_all(self, limit: int = 2) -> List[List[List[int]]]:
        n, k = self.n, self.k
        grid = [[0] * n for _ in range(n)]
        row_cnt = [0] * n
        col_cnt = [0] * n
        reg_cnt = [0] * n
        sols: List[List[List[int]]] = []

        def can_place(r: int, c: int) -> bool:
            if row_cnt[r] >= k or col_cnt[c] >= k or reg_cnt[self.regions[r][c]] >= k:
                return False
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 1:
                        return False
            return True

        def backtrack(r: int, start_c: int) -> None:
            if len(sols) >= limit:
                return
            if r == n:
                if all(x == k for x in col_cnt) and all(x == k for x in reg_cnt):
                    sols.append([row[:] for row in grid])
                return
            if row_cnt[r] == k:
                backtrack(r + 1, 0)
                return
            rem_rows = n - r
            for c in range(n):
                if col_cnt[c] + rem_rows < k:
                    return
            for c in range(start_c, n):
                if can_place(r, c):
                    grid[r][c] = 1
                    row_cnt[r] += 1
                    col_cnt[c] += 1
                    reg_cnt[self.regions[r][c]] += 1
                    backtrack(r, c + 2)
                    grid[r][c] = 0
                    row_cnt[r] -= 1
                    col_cnt[c] -= 1
                    reg_cnt[self.regions[r][c]] -= 1

        backtrack(0, 0)
        return sols


PUZZLE_5X5_1STAR = [
    [0, 0, 1, 1, 1],
    [0, 2, 2, 1, 3],
    [0, 2, 4, 3, 3],
    [2, 2, 4, 4, 3],
    [4, 4, 4, 3, 3],
]
