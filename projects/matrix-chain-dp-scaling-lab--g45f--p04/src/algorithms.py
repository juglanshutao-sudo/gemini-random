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
    """Explicit-stack iterative top-down memoized MCM solver (immune to RecursionError)."""
    n = _validate_dims(dims)
    if n == 1:
        return 0
    memo: dict[tuple[int, int], int] = {}
    stack: list[tuple[int, int, bool]] = [(0, n - 1, False)]
    while stack:
        i, j, expanded = stack.pop()
        if i == j:
            continue
        key = (i, j)
        if key in memo:
            continue
        if not expanded:
            stack.append((i, j, True))
            for k in range(i, j):
                if i < k and (i, k) not in memo:
                    stack.append((i, k, False))
                if k + 1 < j and (k + 1, j) not in memo:
                    stack.append((k + 1, j, False))
        else:
            di = dims[i]
            dj1 = dims[j + 1]
            best = (0 if i == i else memo[(i, i)]) + (0 if i + 1 == j else memo[(i + 1, j)]) + di * dims[i + 1] * dj1
            for k in range(i + 1, j):
                left = 0 if i == k else memo[(i, k)]
                right = 0 if k + 1 == j else memo[(k + 1, j)]
                cost = left + right + di * dims[k + 1] * dj1
                if cost < best:
                    best = cost
            memo[key] = best
    return memo[(0, n - 1)]


def mcm_bottom_up_diagonal(dims: Sequence[int]) -> int:
    n = _validate_dims(dims)
    dp = [[0] * n for _ in range(n)]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            di = dims[i]
            dj1 = dims[j + 1]
            row_i = dp[i]
            best = row_i[i] + dp[i + 1][j] + di * dims[i + 1] * dj1
            for k in range(i + 1, j):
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
            best = row_i[i] + col_j[i + 1] + di * dims[i + 1] * dj1
            for k in range(i + 1, j):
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
