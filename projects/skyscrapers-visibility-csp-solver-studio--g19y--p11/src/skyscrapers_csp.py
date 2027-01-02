"""Skyscrapers (Towers) Latin-Square + Visibility Clues CSP Solver (V2 — validation & prefix pruning)."""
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
    if n < 1 or limit < 1:
        raise ValueError("n and limit must be >= 1")
    if not (len(top) == len(bottom) == len(left) == len(right) == n):
        raise ValueError("Clue lengths must match grid size n")
    for arr in (top, bottom, left, right):
        if any((not isinstance(x, int)) or x < 0 or x > n for x in arr):
            raise ValueError("Each clue must be an integer in [0, n]")

    grid = [[0] * n for _ in range(n)]
    row_used = [set() for _ in range(n)]
    col_used = [set() for _ in range(n)]
    solutions: list[list[list[int]]] = []

    def prefix_ok(seq: list[int], clue: int, rem: int) -> bool:
        if clue == 0:
            return True
        vis = visible_count(seq)
        return vis <= clue and vis + rem >= clue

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
            ok = prefix_ok(grid[r][: c + 1], left[r], n - 1 - c)
            if ok:
                col_prefix = [grid[rr][c] for rr in range(r + 1)]
                ok = prefix_ok(col_prefix, top[c], n - 1 - r)
            if ok and c == n - 1 and right[r] and visible_count(grid[r][::-1]) != right[r]:
                ok = False
            if ok and r == n - 1 and bottom[c] and visible_count([grid[rr][c] for rr in range(n - 1, -1, -1)]) != bottom[c]:
                ok = False
            if ok:
                bt(pos + 1)
            grid[r][c] = 0
            row_used[r].remove(val)
            col_used[c].remove(val)

    bt(0)
    return solutions
