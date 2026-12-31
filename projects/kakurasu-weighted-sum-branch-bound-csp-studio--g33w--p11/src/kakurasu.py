"""Kakurasu weighted row/column sum logic puzzle & branch-and-bound CSP solver."""
from __future__ import annotations
from typing import List, Optional


def solve_kakurasu(row_clues: List[int], col_clues: List[int]) -> Optional[List[List[int]]]:
    rows, cols = len(row_clues), len(col_clues)
    if rows == 0 or cols == 0:
        return None
    row_valid: List[List[int]] = []
    for r in range(rows):
        target = row_clues[r]
        cands = []
        for mask in range(1 << cols):
            s = sum((c + 1) for c in range(cols) if (mask >> c) & 1)
            if s == target:
                cands.append(mask)
        if not cands:
            return None
        row_valid.append(cands)

    suffix_max = [0] * (rows + 1)
    for r in range(rows - 1, -1, -1):
        suffix_max[r] = suffix_max[r + 1] + (r + 1)

    col_sum = [0] * cols
    chosen = [0] * rows

    def dfs(r: int) -> bool:
        if r == rows:
            return all(col_sum[c] == col_clues[c] for c in range(cols))
        rem = suffix_max[r + 1]
        rw = r + 1
        for mask in row_valid[r]:
            ok = True
            for c in range(cols):
                ns = col_sum[c] + (rw if (mask >> c) & 1 else 0)
                if ns > col_clues[c] or ns + rem < col_clues[c]:
                    ok = False
                    break
            if not ok:
                continue
            for c in range(cols):
                if (mask >> c) & 1:
                    col_sum[c] += rw
            chosen[r] = mask
            if dfs(r + 1):
                return True
            for c in range(cols):
                if (mask >> c) & 1:
                    col_sum[c] -= rw
        return False

    if not dfs(0):
        return None
    return [[1 if (chosen[r] >> c) & 1 else 0 for c in range(cols)] for r in range(rows)]


def verify_kakurasu(grid: List[List[int]], row_clues: List[int], col_clues: List[int]) -> bool:
    rows, cols = len(row_clues), len(col_clues)
    if len(grid) != rows or any(len(row) != cols for row in grid):
        return False
    for r in range(rows):
        if sum((c + 1) for c in range(cols) if grid[r][c]) != row_clues[r]:
            return False
    for c in range(cols):
        if sum((r + 1) for r in range(rows) if grid[r][c]) != col_clues[c]:
            return False
    return True
