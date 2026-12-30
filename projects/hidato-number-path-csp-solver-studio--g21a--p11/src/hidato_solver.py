"""Hidato (8-neighbor) / Numbrix (4-neighbor) Hamiltonian-path CSP solver (V2)."""

from __future__ import annotations


def _validate_board(board: list[list[int]]) -> tuple[int, int, int, dict[int, tuple[int, int]]]:
    if not board or not board[0]:
        raise ValueError("Board must be non-empty")
    rows, cols = len(board), len(board[0])
    if any(len(r) != cols for r in board):
        raise ValueError("Board must be rectangular")
    playable = [(r, c) for r in range(rows) for c in range(cols) if board[r][c] != -1]
    total = len(playable)
    clues: dict[int, tuple[int, int]] = {}
    for r, c in playable:
        val = board[r][c]
        if val < -1 or val > total:
            raise ValueError(f"Clue {val} out of valid range [-1, {total}]")
        if val > 0:
            if val in clues:
                raise ValueError(f"Duplicate clue {val}")
            clues[val] = (r, c)
    return rows, cols, total, clues


def _all_solutions(board: list[list[int]], diagonal: bool = True, limit: int = 1) -> list[list[list[int]]]:
    rows, cols, total, clues = _validate_board(board)
    dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diagonal:
        dirs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]

    grid = [list(r) for r in board]
    sols: list[list[list[int]]] = []

    def nbrs(r: int, c: int):
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != -1:
                yield nr, nc

    def dist_ok(r1: int, c1: int, r2: int, c2: int, steps: int) -> bool:
        if diagonal:
            return max(abs(r1 - r2), abs(c1 - c2)) <= steps
        return abs(r1 - r2) + abs(c1 - c2) <= steps

    def dfs(r: int, c: int, val: int) -> None:
        if len(sols) >= limit:
            return
        if val == total:
            sols.append([list(row) for row in grid])
            return
        nxt = val + 1
        if nxt in clues:
            tr, tc = clues[nxt]
            if any((tr, tc) == p for p in nbrs(r, c)):
                dfs(tr, tc, nxt)
            return
        cands = [(nr, nc) for nr, nc in nbrs(r, c) if grid[nr][nc] == 0]
        next_clues = [k for k in clues if k > nxt]
        if next_clues:
            nk = min(next_clues)
            tr, tc = clues[nk]
            cands = [(nr, nc) for nr, nc in cands if dist_ok(nr, nc, tr, tc, nk - nxt)]
        cands.sort(key=lambda p: sum(1 for ar, ac in nbrs(*p) if grid[ar][ac] == 0))
        for nr, nc in cands:
            grid[nr][nc] = nxt
            dfs(nr, nc, nxt)
            grid[nr][nc] = 0

    if 1 in clues:
        dfs(clues[1][0], clues[1][1], 1)
    else:
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == 0:
                    grid[r][c] = 1
                    dfs(r, c, 1)
                    grid[r][c] = 0
    return sols


def solve_hidato(board: list[list[int]], diagonal: bool = True) -> list[list[int]] | None:
    sols = _all_solutions(board, diagonal=diagonal, limit=1)
    return sols[0] if sols else None


def count_solutions(board: list[list[int]], diagonal: bool = True, limit: int = 2) -> int:
    return len(_all_solutions(board, diagonal=diagonal, limit=limit))
