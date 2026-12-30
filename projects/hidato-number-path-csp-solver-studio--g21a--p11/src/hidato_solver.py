"""Hidato (8-neighbor) & Numbrix (4-neighbor) Hamiltonian-path CSP solver with Chebyshev/Manhattan distance pruning."""
from __future__ import annotations

DIRS8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
DIRS4 = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def solve_hidato(grid: list[list[int]], diagonal: bool = True) -> list[list[int]] | None:
    """Solve Hidato/Numbrix grid where 0=empty, -1=blocked, 1..N=given clues."""
    h, w = len(grid), len(grid[0])
    board = [row[:] for row in grid]
    dirs = DIRS8 if diagonal else DIRS4
    clues: dict[int, tuple[int, int]] = {}
    total = 0
    for r in range(h):
        for c in range(w):
            if board[r][c] != -1:
                total += 1
                if board[r][c] > 0:
                    clues[board[r][c]] = (r, c)
    if 1 not in clues:
        return None
    clue_nums = sorted(clues.keys())

    def dist(a: tuple[int, int], b: tuple[int, int]) -> int:
        dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
        return max(dr, dc) if diagonal else dr + dc

    def next_clue_after(v: int) -> int | None:
        for cn in clue_nums:
            if cn > v:
                return cn
        return None

    def dfs(r: int, c: int, val: int) -> bool:
        if val == total:
            return True
        nxt = val + 1
        if nxt in clues:
            nr, nc = clues[nxt]
            if dist((r, c), (nr, nc)) == 1:
                return dfs(nr, nc, nxt)
            return False
        nc_val = next_clue_after(val)
        cands = []
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and board[nr][nc] == 0:
                if nc_val is not None and dist((nr, nc), clues[nc_val]) > (nc_val - nxt):
                    continue
                # Warnsdorff degree heuristic
                deg = sum(1 for d2r, d2c in dirs if 0 <= nr + d2r < h and 0 <= nc + d2c < w and board[nr + d2r][nc + d2c] == 0)
                cands.append((deg, nr, nc))
        cands.sort()
        for _, nr, nc in cands:
            board[nr][nc] = nxt
            if dfs(nr, nc, nxt):
                return True
            board[nr][nc] = 0
        return False

    sr, sc = clues[1]
    return board if dfs(sr, sc, 1) else None
