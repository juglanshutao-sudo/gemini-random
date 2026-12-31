"""Nonogram / Picross Line-Constraint Propagation & Backtracking CSP Solver."""
from __future__ import annotations
from typing import List, Optional


def line_possibilities(length: int, clues: List[int], current: List[int]) -> List[List[int]]:
    """Generate all valid binary rows matching clues and partial assignment (-1=unknown, 0=empty, 1=fill)."""
    if not clues or clues == [0]:
        return [[0] * length] if all(v != 1 for v in current) else []
    res: List[List[int]] = []

    def dfs(pos: int, ci: int, buf: List[int]):
        if ci == len(clues):
            if all(current[k] != 1 for k in range(pos, length)):
                res.append(buf + [0] * (length - pos))
            return
        blk = clues[ci]
        rem_min = sum(clues[ci:]) + (len(clues) - ci - 1)
        for start in range(pos, length - rem_min + 1):
            if any(current[k] == 1 for k in range(pos, start)):
                break
            if any(current[k] == 0 for k in range(start, start + blk)):
                continue
            end = start + blk
            if end < length and current[end] == 1:
                continue
            seg = [0] * (start - pos) + [1] * blk + ([0] if end < length else [])
            dfs(min(length, end + 1), ci + 1, buf + seg)

    dfs(0, 0, [])
    return res


def verify_nonogram(grid: List[List[int]], row_clues: List[List[int]], col_clues: List[List[int]]) -> bool:
    def runs(seq: List[int]) -> List[int]:
        out, c = [], 0
        for v in seq:
            if v == 1:
                c += 1
            elif c > 0:
                out.append(c); c = 0
        if c > 0:
            out.append(c)
        return out or [0]

    h, w = len(row_clues), len(col_clues)
    if len(grid) != h or any(len(r) != w for r in grid):
        return False
    for r in range(h):
        if runs(grid[r]) != (row_clues[r] or [0]):
            return False
    for c in range(w):
        if runs([grid[r][c] for r in range(h)]) != (col_clues[c] or [0]):
            return False
    return True


def solve_nonogram(row_clues: List[List[int]], col_clues: List[List[int]]) -> Optional[List[List[int]]]:
    h, w = len(row_clues), len(col_clues)
    grid = [[-1] * w for _ in range(h)]

    def propagate(g: List[List[int]]) -> bool:
        changed = True
        while changed:
            changed = False
            for r in range(h):
                poss = line_possibilities(w, row_clues[r], g[r])
                if not poss:
                    return False
                for c in range(w):
                    if g[r][c] == -1:
                        vals = {p[c] for p in poss}
                        if len(vals) == 1:
                            g[r][c] = next(iter(vals)); changed = True
            for c in range(w):
                col = [g[r][c] for r in range(h)]
                poss = line_possibilities(h, col_clues[c], col)
                if not poss:
                    return False
                for r in range(h):
                    if g[r][c] == -1:
                        vals = {p[r] for p in poss}
                        if len(vals) == 1:
                            g[r][c] = next(iter(vals)); changed = True
        return True

    def search(g: List[List[int]]) -> Optional[List[List[int]]]:
        if not propagate(g):
            return None
        for r in range(h):
            for c in range(w):
                if g[r][c] == -1:
                    for v in (1, 0):
                        g2 = [row[:] for row in g]
                        g2[r][c] = v
                        sol = search(g2)
                        if sol is not None:
                            return sol
                    return None
        return g

    return search(grid)
