"""Exact bitmask N-Queens enumerator + Min-Conflicts local search solver."""

from __future__ import annotations

import random
from typing import List, Optional


def count_n_queens(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 1:
        raise ValueError("n must be >= 1")
    full = (1 << n) - 1
    total = 0

    def dfs(cols: int, d1: int, d2: int) -> None:
        nonlocal total
        if cols == full:
            total += 1
            return
        avail = full & ~(cols | d1 | d2)
        while avail:
            bit = avail & -avail
            avail ^= bit
            dfs(cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1)

    dfs(0, 0, 0)
    return total


def solve_first_n_queens(n: int) -> Optional[List[int]]:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 1:
        raise ValueError("n must be >= 1")
    full = (1 << n) - 1
    board: List[int] = []

    def dfs(cols: int, d1: int, d2: int) -> bool:
        if cols == full:
            return True
        avail = full & ~(cols | d1 | d2)
        while avail:
            bit = avail & -avail
            avail ^= bit
            board.append(bit.bit_length() - 1)
            if dfs(cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1):
                return True
            board.pop()
        return False

    return board if dfs(0, 0, 0) else None


def verify_n_queens(board: List[int]) -> bool:
    n = len(board)
    if n == 0 or sorted(board) != list(range(n)):
        return False
    d1 = {r - c for r, c in enumerate(board)}
    d2 = {r + c for r, c in enumerate(board)}
    return len(d1) == n and len(d2) == n


def solve_min_conflicts(n: int, seed: int = 45, max_steps: int = 20000) -> Optional[List[int]]:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 1:
        raise ValueError("n must be >= 1")
    if n in (2, 3):
        return None
    if n == 1:
        return [0]
    rng = random.Random(seed)
    board = list(range(n))
    rng.shuffle(board)
    for _ in range(max_steps):
        conflicted = []
        for r in range(n):
            c = board[r]
            for r2 in range(n):
                if r2 != r and (board[r2] == c or abs(board[r2] - c) == abs(r2 - r)):
                    conflicted.append(r)
                    break
        if not conflicted:
            return board
        r = rng.choice(conflicted)
        best_cnt = n + 1
        ties = []
        for c in range(n):
            cnt = sum(1 for r2 in range(n) if r2 != r and (board[r2] == c or abs(board[r2] - c) == abs(r2 - r)))
            if cnt < best_cnt:
                best_cnt = cnt
                ties = [c]
            elif cnt == best_cnt:
                ties.append(c)
        board[r] = rng.choice(ties)
    return board if verify_n_queens(board) else None
