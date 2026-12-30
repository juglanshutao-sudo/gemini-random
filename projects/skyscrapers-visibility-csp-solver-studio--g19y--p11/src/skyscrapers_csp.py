"""Skyscrapers (Towers) Latin-Square + Visibility Clues CSP Solver."""
from __future__ import annotations


def visible_count(seq: list[int]) -> int:
    best = 0
    vis = 0
    for h in seq:
        if h > best:
            best = h
            vis += 1
    return vis


def solve_skyscrapers(n: int, top: list[int], bottom: list[int], left: list[int], right: list[int], limit: int = 2) -> list[list[list[int]]]:
    if not (len(top) == len(bottom) == len(left) == len(right) == n):
        raise ValueError("Clue lengths must match grid size n")
    grid = [[0] * n for _ in range(n)]
    row_used = [set() for _ in range(n)]
    col_used = [set() for _ in range(n)]
    solutions: list[list[list[int]]] = []

    def check_complete_row(r: int) -> bool:
        row = grid[r]
        if left[r] and visible_count(row) != left[r]:
            return False
        if right[r] and visible_count(row[::-1]) != right[r]:
            return False
        return True

    def check_complete_col(c: int) -> bool:
        col = [grid[r][c] for r in range(n)]
        if top[c] and visible_count(col) != top[c]:
            return False
        if bottom[c] and visible_count(col[::-1]) != bottom[c]:
            return False
        return True

    def bt(pos: int):
        if len(solutions) >= limit:
            return
        if pos == n * n:
            solutions.append([row[:] for row in grid])
            return
        r, c = divmod(pos, n)
        for val in range(1, n + 1):
            if val in row_used[r] or val in col_used[c]:
                continue
            grid[r][c] = val
            row_used[r].add(val)
            col_used[c].add(val)
            ok = True
            if c == n - 1 and not check_complete_row(r):
                ok = False
            if ok and r == n - 1 and not check_complete_col(c):
                ok = False
            if ok:
                bt(pos + 1)
            grid[r][c] = 0
            row_used[r].remove(val)
            col_used[c].remove(val)

    bt(0)
    return solutions
