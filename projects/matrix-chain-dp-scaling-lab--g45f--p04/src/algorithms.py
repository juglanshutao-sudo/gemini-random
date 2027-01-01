"""Four Matrix Chain Multiplication solvers: Memoized Top-Down, Diagonal Bottom-Up, Row-Order Bottom-Up, Greedy Min-Interior Heuristic."""

from __future__ import annotations

from typing import Sequence


def _validate_dims(dims: Sequence[int]) -> int:
    if len(dims) < 2:
        raise ValueError("dims must contain at least 2 entries (1 matrix)")
    if any(d <= 0 for d in dims):
        raise ValueError("all matrix dimensions must be positive")
    return len(dims) - 1


def mcm_top_down_memo(dims: Sequence[int]) -> int:
    n = _validate_dims(dims)
    memo: dict[tuple[int, int], int] = {}

    def solve(i: int, j: int) -> int:
        if i == j:
            return 0
        key = (i, j)
        if key in memo:
            return memo[key]
        di = dims[i]
        dj1 = dims[j + 1]
        best = 10**30
        for k in range(i, j):
            cost = solve(i, k) + solve(k + 1, j) + di * dims[k + 1] * dj1
            if cost < best:
                best = cost
        memo[key] = best
        return best

    return solve(0, n - 1)


def mcm_bottom_up_diagonal(dims: Sequence[int]) -> int:
    n = _validate_dims(dims)
    dp = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            di = dims[i]
            dj1 = dims[j + 1]
            best = 10**30
            row_i = dp[i]
            for k in range(i, j):
                cost = row_i[k] + dp[k + 1][j] + di * dims[k + 1] * dj1
                if cost < best:
                    best = cost
            row_i[j] = best
    return dp[0][n - 1]


def mcm_bottom_up_row_order(dims: Sequence[int]) -> int:
    """Cache-friendly reverse-i, forward-j bottom-up DP with transposed helper table."""
    n = _validate_dims(dims)
    dp = [[0] * n for _ in range(n)]
    dp_t = [[0] * n for _ in range(n)]  # dp_t[j][k+1] == dp[k+1][j]
    for i in range(n - 2, -1, -1):
        row_i = dp[i]
        di = dims[i]
        for j in range(i + 1, n):
            dj1 = dims[j + 1]
            col_j = dp_t[j]
            best = 10**30
            for k in range(i, j):
                cost = row_i[k] + col_j[k + 1] + di * dims[k + 1] * dj1
                if cost < best:
                    best = cost
            row_i[j] = best
            col_j[i] = best
    return dp[0][n - 1]


def mcm_greedy_max_dim(dims: Sequence[int]) -> int:
    """O(n^2) greedy heuristic: repeatedly contract the largest interior dimension."""
    _validate_dims(dims)
    arr = list(dims)
    total = 0
    while len(arr) > 2:
        best_idx = 1
        best_val = arr[1]
        for idx in range(2, len(arr) - 1):
            if arr[idx] > best_val:
                best_val = arr[idx]
                best_idx = idx
        total += arr[best_idx - 1] * arr[best_idx] * arr[best_idx + 1]
        arr.pop(best_idx)
    return total
