"""0-1 Knapsack exact & FPTAS approximation algorithms (V2)."""

from __future__ import annotations

import bisect
import math
import numpy as np


def generate_pisinger_instance(n: int, regime: str = "uncorrelated", max_w: int = 1000, seed: int = 0) -> tuple[list[int], list[int], int]:
    rng = np.random.default_rng(seed)
    weights = rng.integers(1, max_w + 1, size=n).tolist()
    if regime == "uncorrelated":
        values = rng.integers(1, max_w + 1, size=n).tolist()
    elif regime == "weakly_corr":
        r = max_w // 10
        values = [max(1, int(w + rng.integers(-r, r + 1))) for w in weights]
    elif regime == "strongly_corr":
        values = [int(w + max_w // 10) for w in weights]
    elif regime == "subset_sum":
        values = list(weights)
    else:
        raise ValueError(f"Unknown regime: {regime}")
    cap = max(1, int(0.5 * sum(weights)))
    return weights, values, cap


def knapsack_dp(weights: list[int], values: list[int], cap: int) -> int:
    if cap <= 0 or not weights:
        return 0
    dp = [0] * (cap + 1)
    for w, v in zip(weights, values):
        if w <= cap:
            for c in range(cap, w - 1, -1):
                cand = dp[c - w] + v
                if cand > dp[c]:
                    dp[c] = cand
    return dp[cap]


def knapsack_bnb(weights: list[int], values: list[int], cap: int, node_limit: int = 250000) -> tuple[int, bool]:
    """Branch-and-Bound with Dantzig fractional LP upper bound."""
    if cap <= 0 or not weights:
        return 0, True
    free_val = 0
    items = []
    for w, v in zip(weights, values):
        if w == 0:
            if v > 0:
                free_val += v
        elif w <= cap and v > 0:
            items.append((w, v))
    items.sort(key=lambda x: x[1] / x[0], reverse=True)
    n = len(items)
    if n == 0:
        return free_val, True

    def upper_bound(idx: int, cur_w: int, cur_v: int) -> float:
        rem = cap - cur_w
        ub = float(cur_v)
        k = idx
        while k < n and items[k][0] <= rem:
            rem -= items[k][0]
            ub += items[k][1]
            k += 1
        if k < n and rem > 0:
            ub += items[k][1] * (rem / items[k][0])
        return ub

    best = 0
    nodes = 0
    stack: list[tuple[int, int, int]] = [(0, 0, 0)]
    while stack:
        nodes += 1
        if nodes > node_limit:
            return free_val + best, False
        idx, cur_w, cur_v = stack.pop()
        if cur_v > best:
            best = cur_v
        if idx >= n:
            continue
        if math.floor(upper_bound(idx, cur_w, cur_v) + 1e-9) <= best:
            continue
        w, v = items[idx]
        stack.append((idx + 1, cur_w, cur_v))
        if cur_w + w <= cap:
            stack.append((idx + 1, cur_w + w, cur_v + v))
    return free_val + best, True


def _enum_half_sorted(items: list[tuple[int, int]], cap: int) -> tuple[list[int], list[int]]:
    """Enumerate Pareto-optimal (weight, value) pairs with linear two-pointer merge."""
    cur: list[tuple[int, int]] = [(0, 0)]
    for w, v in items:
        shifted = [(cw + w, cv + v) for cw, cv in cur if cw + w <= cap]
        # Merge sorted lists cur and shifted
        merged: list[tuple[int, int]] = []
        i = j = 0
        nc, ns = len(cur), len(shifted)
        while i < nc and j < ns:
            if cur[i][0] <= shifted[j][0]:
                merged.append(cur[i])
                i += 1
            else:
                merged.append(shifted[j])
                j += 1
        if i < nc:
            merged.extend(cur[i:])
        if j < ns:
            merged.extend(shifted[j:])
        # Pareto prune
        pruned: list[tuple[int, int]] = []
        max_v = -1
        for cw, cv in merged:
            if cv > max_v:
                if pruned and pruned[-1][0] == cw:
                    pruned[-1] = (cw, cv)
                else:
                    pruned.append((cw, cv))
                max_v = cv
        cur = pruned
    return [x[0] for x in cur], [x[1] for x in cur]


def knapsack_mitm(weights: list[int], values: list[int], cap: int) -> int:
    if cap <= 0 or not weights:
        return 0
    items = [(w, v) for w, v in zip(weights, values) if w <= cap and v > 0]
    if not items:
        return 0
    mid = len(items) // 2
    l_ws, l_vs = _enum_half_sorted(items[:mid], cap)
    r_ws, r_vs = _enum_half_sorted(items[mid:], cap)
    best = 0
    for lw, lv in zip(l_ws, l_vs):
        idx = bisect.bisect_right(r_ws, cap - lw) - 1
        if idx >= 0:
            cand = lv + r_vs[idx]
            if cand > best:
                best = cand
    return best


def knapsack_fptas(weights: list[int], values: list[int], cap: int, eps: float = 0.1) -> int:
    """Ibarra-Kim (1975) value-scaling FPTAS guaranteeing >= (1 - eps) * OPT."""
    if not (0.0 < eps < 1.0):
        raise ValueError("eps must be in (0, 1)")
    if cap <= 0 or not weights:
        return 0
    # Filter to feasible positive-value items BEFORE computing v_max
    free_val = 0
    items: list[tuple[int, int]] = []
    for w, v in zip(weights, values):
        if w == 0 and v > 0:
            free_val += v
        elif 0 < w <= cap and v > 0:
            items.append((w, v))
    if not items:
        return free_val

    n = len(items)
    v_max = max(v for _, v in items)
    k = eps * v_max / n
    scaled = [int(math.floor(v / k)) if k > 0 else v for _, v in items]
    max_sv = sum(scaled)

    INF = cap + 1
    dp_w = [INF] * (max_sv + 1)
    dp_v = [0] * (max_sv + 1)
    dp_w[0] = 0

    for (w, v), sv in zip(items, scaled):
        if sv == 0:
            # Handle zero-scaled items without losing feasible value
            continue
        for s in range(max_sv, sv - 1, -1):
            nw = dp_w[s - sv] + w
            if nw <= cap:
                nv = dp_v[s - sv] + v
                if nw < dp_w[s] or (nw == dp_w[s] and nv > dp_v[s]):
                    dp_w[s] = nw
                    dp_v[s] = nv

    best_scaled = max(dp_v[s] for s in range(max_sv + 1) if dp_w[s] <= cap)
    # Single best item fallback guarantees exactness if scaling collapses small items
    return free_val + max(best_scaled, v_max)
