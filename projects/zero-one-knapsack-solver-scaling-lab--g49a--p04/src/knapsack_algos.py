"""Exact 0/1 Knapsack 4-algorithm suite: 1D DP, Memoized DP, Branch-and-Bound, Meet-in-the-Middle."""
from __future__ import annotations
import bisect
from typing import Dict, List, Tuple

Item = Tuple[int, int]  # (weight, value)


def _validate(items: List[Item], capacity: int) -> None:
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError(f"capacity must be non-negative int, got {capacity!r}")
    for w, v in items:
        if not (isinstance(w, int) and isinstance(v, int)) or isinstance(w, bool) or isinstance(v, bool):
            raise ValueError("Item weight and value must be integers")
        if w < 0 or v < 0:
            raise ValueError("Item weight and value must be non-negative")


def dp_1d_knapsack(items: List[Item], capacity: int) -> int:
    _validate(items, capacity)
    dp = [0] * (capacity + 1)
    for w, v in items:
        if w > capacity:
            continue
        if w == 0:
            for c in range(capacity + 1):
                dp[c] += v
        else:
            for c in range(capacity, w - 1, -1):
                cand = dp[c - w] + v
                if cand > dp[c]:
                    dp[c] = cand
    return dp[capacity]


def memo_dp_knapsack(items: List[Item], capacity: int) -> int:
    _validate(items, capacity)
    zero_val = sum(v for w, v in items if w == 0)
    pos = [(w, v) for w, v in items if 0 < w <= capacity]
    n = len(pos)
    memo: Dict[Tuple[int, int], int] = {}

    def solve(i: int, rem: int) -> int:
        if i == n or rem == 0:
            return 0
        key = (i, rem)
        if key in memo:
            return memo[key]
        w, v = pos[i]
        best = solve(i + 1, rem)
        if w <= rem:
            cand = v + solve(i + 1, rem - w)
            if cand > best:
                best = cand
        memo[key] = best
        return best

    return zero_val + solve(0, capacity)


def branch_and_bound_knapsack(items: List[Item], capacity: int) -> int:
    _validate(items, capacity)
    zero_val = sum(v for w, v in items if w == 0)
    pos = [(w, v) for w, v in items if 0 < w <= capacity]
    pos.sort(key=lambda x: x[1] / x[0], reverse=True)
    n = len(pos)
    weights = [x[0] for x in pos]
    values = [x[1] for x in pos]

    def upper_bound(idx: int, cur_w: int, cur_v: int) -> float:
        rem = capacity - cur_w
        ub = float(cur_v)
        for i in range(idx, n):
            wi = weights[i]
            if wi <= rem:
                rem -= wi
                ub += values[i]
            else:
                ub += values[i] * (rem / wi)
                break
        return ub

    best = 0
    # Iterative DFS stack: (idx, cur_w, cur_v)
    stack = [(0, 0, 0)]
    while stack:
        idx, cw, cv = stack.pop()
        if cv > best:
            best = cv
        if idx == n:
            continue
        if upper_bound(idx, cw, cv) <= best + 1e-9:
            continue
        # Push skip first so take is explored first (stronger lower bound)
        stack.append((idx + 1, cw, cv))
        nw = cw + weights[idx]
        if nw <= capacity:
            stack.append((idx + 1, nw, cv + values[idx]))
    return best + zero_val


def meet_in_middle_knapsack(items: List[Item], capacity: int) -> int:
    _validate(items, capacity)
    zero_val = sum(v for w, v in items if w == 0)
    pos = [(w, v) for w, v in items if 0 < w <= capacity]
    mid = len(pos) // 2
    left_items = pos[:mid]
    right_items = pos[mid:]

    def enum_subsets(sub: List[Item]) -> List[Tuple[int, int]]:
        res = [(0, 0)]
        for w, v in sub:
            nxt = [(cw + w, cv + v) for cw, cv in res if cw + w <= capacity]
            res.extend(nxt)
        return res

    left_sub = enum_subsets(left_items)
    right_sub = enum_subsets(right_items)
    right_sub.sort(key=lambda x: (x[0], -x[1]))
    # Keep strictly increasing Pareto frontier of (weight, max_value)
    r_weights: List[int] = []
    r_values: List[int] = []
    max_v = -1
    for w, v in right_sub:
        if v > max_v:
            r_weights.append(w)
            r_values.append(v)
            max_v = v

    best = 0
    for lw, lv in left_sub:
        rem = capacity - lw
        idx = bisect.bisect_right(r_weights, rem) - 1
        if idx >= 0:
            cand = lv + r_values[idx]
            if cand > best:
                best = cand
    return best + zero_val
