from typing import List, Optional, Tuple


def verify_solution(regions: List[List[int]], grid: List[List[int]], stars_per_unit: int = 1) -> bool:
    """Verify a Star Battle solution: exact stars per row, col, region, and no 8-neighbor touching."""
    n = len(regions)
    if n == 0 or len(grid) != n or stars_per_unit < 1:
        return False
    for r in range(n):
        if len(regions[r]) != n or len(grid[r]) != n:
            return False
    reg_counts = {}
    for r in range(n):
        if sum(1 for c in range(n) if grid[r][c] == 1) != stars_per_unit:
            return False
        for c in range(n):
            v = grid[r][c]
            if v not in (0, 1):
                return False
            reg = regions[r][c]
            reg_counts[reg] = reg_counts.get(reg, 0) + v
            if v == 1:
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == 1:
                            return False
    for c in range(n):
        if sum(grid[r][c] for r in range(n)) != stars_per_unit:
            return False
    if not reg_counts or any(cnt != stars_per_unit for cnt in reg_counts.values()):
        return False
    return True


def solve_starbattle(regions: List[List[int]], stars_per_unit: int = 1) -> Optional[List[List[int]]]:
    """Backtracking CSP solver for Star Battle puzzles."""
    n = len(regions)
    if n == 0 or stars_per_unit < 1 or any(len(row) != n for row in regions):
        return None
    grid = [[0] * n for _ in range(n)]
    col_cnt = [0] * n
    reg_ids = sorted({regions[r][c] for r in range(n) for c in range(n)})
    if len(reg_ids) != n:
        return None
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

    def backtrack(r: int, start_c: int, placed_in_row: int) -> bool:
        if r == n:
            return all(v == stars_per_unit for v in col_cnt) and all(v == stars_per_unit for v in reg_cnt.values())
        if placed_in_row == stars_per_unit:
            return backtrack(r + 1, 0, 0)
        rem_need = stars_per_unit - placed_in_row
        if n - start_c < rem_need:
            return False
        for c in range(start_c, n):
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


SAMPLE_5X5 = [
    [0, 0, 0, 1, 1],
    [0, 2, 0, 1, 1],
    [2, 2, 2, 3, 1],
    [2, 4, 3, 3, 3],
    [4, 4, 4, 4, 3],
]
