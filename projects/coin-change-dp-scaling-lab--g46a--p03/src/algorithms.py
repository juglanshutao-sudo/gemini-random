"""Four Minimum Coin Change solvers: Bottom-Up 1D DP, Iterative Top-Down Memo, BFS Shortest-Path, Branch-and-Bound."""

from __future__ import annotations

import math
from collections import deque
from typing import Sequence


def _validate(coins: Sequence[int], amount: int) -> list[int]:
    if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
        raise ValueError("amount must be a non-negative integer")
    if not coins:
        raise ValueError("coins must be non-empty")
    for c in coins:
        if isinstance(c, bool) or not isinstance(c, int) or c <= 0:
            raise ValueError("all coin denominations must be positive integers")
    return sorted(set(coins))


def coin_change_bottom_up(coins: Sequence[int], amount: int) -> int:
    uniq = _validate(coins, amount)
    if amount == 0:
        return 0
    inf = amount + 1
    dp = [inf] * (amount + 1)
    dp[0] = 0
    for c in uniq:
        for a in range(c, amount + 1):
            cand = dp[a - c] + 1
            if cand < dp[a]:
                dp[a] = cand
    return -1 if dp[amount] == inf else dp[amount]


def coin_change_top_down_memo(coins: Sequence[int], amount: int) -> int:
    """Explicit-stack iterative memoized solver with O(amount) stack deduplication."""
    uniq = _validate(coins, amount)
    if amount == 0:
        return 0
    inf = amount + 1
    memo: dict[int, int] = {0: 0}
    scheduled = bytearray(amount + 1)
    scheduled[0] = 1
    scheduled[amount] = 1
    stack: list[tuple[int, bool]] = [(amount, False)]
    while stack:
        rem, expanded = stack.pop()
        if rem in memo:
            continue
        if not expanded:
            stack.append((rem, True))
            for c in uniq:
                nxt = rem - c
                if nxt >= 0 and not scheduled[nxt]:
                    scheduled[nxt] = 1
                    stack.append((nxt, False))
        else:
            best = inf
            for c in uniq:
                if rem >= c:
                    sub = memo[rem - c]
                    if sub + 1 < best:
                        best = sub + 1
            memo[rem] = best
    return -1 if memo[amount] == inf else memo[amount]


def coin_change_bfs(coins: Sequence[int], amount: int) -> int:
    """Unweighted shortest-path BFS from 0 to amount."""
    uniq = _validate(coins, amount)
    if amount == 0:
        return 0
    visited = bytearray(amount + 1)
    visited[0] = 1
    q = deque([(0, 0)])
    while q:
        cur, dist = q.popleft()
        nd = dist + 1
        for c in uniq:
            nxt = cur + c
            if nxt == amount:
                return nd
            if nxt < amount and not visited[nxt]:
                visited[nxt] = 1
                q.append((nxt, nd))
    return -1


def coin_change_branch_and_bound(coins: Sequence[int], amount: int) -> int:
    """Descending-denomination DFS with GCD pre-check and ceil(rem/c) lower-bound pruning."""
    uniq = sorted(_validate(coins, amount), reverse=True)
    if amount == 0:
        return 0
    if amount % math.gcd(*uniq) != 0:
        return -1
    best = amount + 1

    def dfs(idx: int, rem: int, used: int) -> None:
        nonlocal best
        if rem == 0:
            if used < best:
                best = used
            return
        if idx == len(uniq):
            return
        c = uniq[idx]
        if used + (rem + c - 1) // c >= best:
            return
        max_k = rem // c
        for k in range(max_k, -1, -1):
            if used + k >= best:
                continue
            dfs(idx + 1, rem - k * c, used + k)

    dfs(0, amount, 0)
    return -1 if best == amount + 1 else best
