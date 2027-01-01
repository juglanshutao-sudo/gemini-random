"""Exact 0/1 Knapsack 4-algorithm suite (V2: exact integer B&B bound, iterative memo DP, generator-safe)."""
from __future__ import annotations
import bisect
from functools import cmp_to_key
from typing import Dict, Iterable, List, Tuple

Item = Tuple[int, int]


def _validate(items: Iterable[Item], capacity: int) -> List[Item]:
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError(f"capacity must be non-negative int, got {capacity!r}")
    item_list = list(items)
    for w, v in item_list:
        if not (isinstance(w, int) and isinstance(v, int)) or isinstance(w, bool) or isinstance(v, bool):
            raise ValueError("Item weight and value must be integers")
        if w < 0 or v < 0:
            raise ValueError("Item weight and value must be non-negative")
    return item_list


def dp_1d_knapsack(items: Iterable[Item], capacity: int) -> int:
    item_list = _validate(items, capacity)
    dp = [0] * (capacity + 1)
    for w, v in item_list:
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


def memo_dp_knapsack(items: Iterable[Item], capacity: int) -> int:
    """Iterative stack-based top-down memoized DP (immune to Python RecursionError at n>=1000)."""
    item_list = _validate(items, capacity)
    zero_val = sum(v for w, v in item_list if w == 0)
    pos = [(w, v) for w, v in item_list if 0 < w <= capacity]
    n = len(pos)
    if n == 0 or capacity == 0:
        return zero_val
    memo: Dict[Tuple[int, int], int] = {}
    stack: List[Tuple[int, int, int]] = [(0, capacity, 0)]  # (i, rem, phase)
    while stack:
        i, rem, phase = stack.pop()
        key = (i, rem)
        if key in memo:
            continue
        if i == n or rem == 0:
            memo[key] = 0
            continue
        w, v = pos[i]
        if phase == 0:
            stack.append((i, rem, 1))
            if (i + 1, rem) not in memo:
                stack.append((i + 1, rem, 0))
            if w <= rem and (i + 1, rem - w) not in memo:
                stack.append((i + 1, rem - w, 0))
        else:
            best = memo[(i + 1, rem)]
            if w <= rem:
                cand = v + memo[(i + 1, rem - w)]
                if cand > best:
                    best = cand
            memo[key] = best
    return zero_val + memo[(0, capacity)]


def branch_and_bound_knapsack(items: Iterable[Item], capacity: int) -> int:
    """Exact integer LP-relaxation Branch-and-Bound (no float64 precision loss or OverflowError)."""
    item_list = _validate(items, capacity)
    zero_val = sum(v for w, v in item_list if w == 0)
    pos = [(w, v) for w, v in item_list if 0 < w <= capacity]

    def cmp_density(a: Item, b: Item) -> int:
        # Sort descending by v/w using exact cross-multiplication
        lhs = a[1] * b[0]
        rhs = b[1] * a[0]
        return -1 if lhs > rhs else (1 if lhs < rhs else 0)

    pos.sort(key=cmp_to_key(cmp_density))
    n = len(pos)
    weights = [x[0] for x in pos]
    values = [x[1] for x in pos]

    def upper_bound(idx: int, cur_w: int, cur_v: int) -> int:
        rem = capacity - cur_w
        ub = cur_v
        for i in range(idx, n):
            wi = weights[i]
            if wi <= rem:
                rem -= wi
                ub += values[i]
            else:
                ub += (values[i] * rem) // wi
                break
        return ub

    best = 0
    stack = [(0, 0, 0)]
    while stack:
        idx, cw, cv = stack.pop()
        if cv > best:
            best = cv
        if idx == n:
            continue
        if upper_bound(idx, cw, cv) <= best:
            continue
        stack.append((idx + 1, cw, cv))
        nw = cw + weights[idx]
        if nw <= capacity:
            stack.append((idx + 1, nw, cv + values[idx]))
    return best + zero_val


def meet_in_middle_knapsack(items: Iterable[Item], capacity: int) -> int:
    item_list = _validate(items, capacity)
    zero_val = sum(v for w, v in item_list if w == 0)
    pos = [(w, v) for w, v in item_list if 0 < w <= capacity]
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
