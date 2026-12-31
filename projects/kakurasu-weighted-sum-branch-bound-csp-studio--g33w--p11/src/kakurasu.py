from typing import List, Optional


def _row_masks_for_sum(cols: int, target: int) -> List[int]:
    if target < 0 or target > cols * (cols + 1) // 2:
        return []
    res: List[int] = []

    def dfs(c: int, rem: int, mask: int) -> None:
        if rem == 0:
            res.append(mask)
            return
        if c == cols or rem < 0:
            return
        # Max remaining sum from columns c..cols-1 (weights c+1..cols)
        max_rem = (cols * (cols + 1) // 2) - (c * (c + 1) // 2)
        if rem > max_rem:
            return
        dfs(c + 1, rem - (c + 1), mask | (1 << c))
        dfs(c + 1, rem, mask)

    dfs(0, target, 0)
    return res


def solve_kakurasu(row_clues: List[int], col_clues: List[int], max_solutions: int = 2) -> List[List[List[int]]]:
    rows, cols = len(row_clues), len(col_clues)
    if rows == 0 or cols == 0:
        raise ValueError("Grid dimensions must be >= 1.")
    if cols > 20:
        raise ValueError("Column count exceeds CSP branch-and-bound limit (20).")
    row_cands = [_row_masks_for_sum(cols, rc) for rc in row_clues]
    if any(not c for c in row_cands):
        return []

    suffix_max = [0] * (rows + 1)
    for r in range(rows - 1, -1, -1):
        suffix_max[r] = suffix_max[r + 1] + (r + 1)

    solutions: List[List[List[int]]] = []
    col_sums = [0] * cols
    chosen: List[int] = [0] * rows

    def backtrack(r: int) -> None:
        if len(solutions) >= max_solutions:
            return
        if r == rows:
            if col_sums == col_clues:
                grid = [[(chosen[i] >> j) & 1 for j in range(cols)] for i in range(rows)]
                solutions.append(grid)
            return
        w = r + 1
        rem_max = suffix_max[r + 1]
        for mask in row_cands[r]:
            ok = True
            for c in range(cols):
                nv = col_sums[c] + (w if (mask >> c) & 1 else 0)
                if nv > col_clues[c] or nv + rem_max < col_clues[c]:
                    ok = False
                    break
            if not ok:
                continue
            for c in range(cols):
                if (mask >> c) & 1:
                    col_sums[c] += w
            chosen[r] = mask
            backtrack(r + 1)
            for c in range(cols):
                if (mask >> c) & 1:
                    col_sums[c] -= w

    backtrack(0)
    return solutions


def verify_kakurasu(grid: List[List[int]], row_clues: List[int], col_clues: List[int]) -> bool:
    rows, cols = len(row_clues), len(col_clues)
    if len(grid) != rows or any(len(row) != cols for row in grid):
        return False
    for r in range(rows):
        for c in range(cols):
            val = grid[r][c]
            if isinstance(val, bool) or val not in (0, 1):
                return False
    for r in range(rows):
        if sum((c + 1) for c in range(cols) if grid[r][c] == 1) != row_clues[r]:
            return False
    for c in range(cols):
        if sum((r + 1) for r in range(rows) if grid[r][c] == 1) != col_clues[c]:
            return False
    return True
