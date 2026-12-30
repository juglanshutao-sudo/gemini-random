"""0-1 Knapsack Solvers: Exact DP, Dantzig-Bound Branch-and-Bound, Meet-in-the-Middle, and FPTAS."""
from __future__ import annotations

import bisect
import math
import numpy as np


def gen_knapsack_instance(n: int, seed: int, regime: str = "uncorrelated", max_w: int = 100) -> tuple[list[int], list[int], int]:
    """Generate Pisinger-style 0-1 knapsack instances: uncorrelated, weakly_corr, strongly_corr."""
    rng = np.random.default_rng(seed)
    w = rng.integers(1, max_w + 1, size=n)
    if regime == "uncorrelated":
        v = rng.integers(1, max_w + 1, size=n)
    elif regime == "weakly_corr":
        noise = rng.integers(-(max_w // 5), (max_w // 5) + 1, size=n)
        v = np.maximum(1, w + noise)
    elif regime == "strongly_corr":
        v = w + max_w // 4
    else:
        raise ValueError(f"Unknown regime: {regime}")
    cap = int(0.5 * int(np.sum(w)))
    return w.tolist(), v.tolist(), cap


def knapsack_dp(weights: list[int], values: list[int], cap: int) -> int:
    """Exact O(n * cap) dynamic programming."""
    dp = [0] * (cap + 1)
    for w, v in zip(weights, values):
        for c in range(cap, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
    return dp[cap]


def knapsack_bnb(weights: list[int], values: list[int], cap: int, node_limit: int = 500000) -> tuple[int, bool]:
    """Exact Branch-and-Bound with Dantzig fractional LP relaxation upper bound."""
    items = sorted(zip(weights, values), key=lambda x: x[1] / x[0], reverse=True)
    n = len(items)
    ws = [x[0] for x in items]
    vs = [x[1] for x in items]

    def upper_bound(idx: int, cur_w: int, cur_v: int) -> float:
        rem = cap - cur_w
        ub = float(cur_v)
        for i in range(idx, n):
            if ws[i] <= rem:
                rem -= ws[i]
                ub += vs[i]
            else:
                ub += vs[i] * (rem / ws[i])
                break
        return ub

    best = 0
    nodes = 0
    aborted = False

    def dfs(idx: int, cur_w: int, cur_v: int):
        nonlocal best, nodes, aborted
        if aborted:
            return
        if cur_v > best:
            best = cur_v
        if idx == n:
            return
        if upper_bound(idx, cur_w, cur_v) <= best + 1e-9:
            return
        nodes += 1
        if nodes > node_limit:
            aborted = True
            return
        if cur_w + ws[idx] <= cap:
            dfs(idx + 1, cur_w + ws[idx], cur_v + vs[idx])
        dfs(idx + 1, cur_w, cur_v)

    dfs(0, 0, 0)
    return best, not aborted


def knapsack_mitm(weights: list[int], values: list[int], cap: int) -> int:
    """Horowitz & Sahni (1974) Meet-in-the-Middle O(2^(n/2) * n) exact solver."""
    n = len(weights)
    mid = n // 2

    def enum_half(ws: list[int], vs: list[int]) -> list[tuple[int, int]]:
        res = [(0, 0)]
        for w, v in zip(ws, vs):
            nxt = [(cw + w, cv + v) for cw, cv in res if cw + w <= cap]
            res.extend(nxt)
        res.sort()
        # Pareto prune dominated pairs
        pruned: list[tuple[int, int]] = []
        max_v = -1
        for cw, cv in res:
            if cv > max_v:
                if pruned and pruned[-1][0] == cw:
                    pruned[-1] = (cw, cv)
                else:
                    pruned.append((cw, cv))
                max_v = cv
        return pruned

    left = enum_half(weights[:mid], values[:mid])
    right = enum_half(weights[mid:], values[mid:])
    r_ws = [x[0] for x in right]
    r_vs = [x[1] for x in right]
    best = 0
    for lw, lv in left:
        idx = bisect.bisect_right(r_ws, cap - lw) - 1
        if idx >= 0 and lv + r_vs[idx] > best:
            best = lv + r_vs[idx]
    return best


def knapsack_fptas(weights: list[int], values: list[int], cap: int, eps: float = 0.1) -> int:
    """Ibarra & Kim (1975) FPTAS achieving >= (1 - eps) * OPT via value scaling."""
    n = len(weights)
    if n == 0:
        return 0
    v_max = max(values)
    k = max((eps * v_max) / n, 1e-12)
    scaled = [int(v / k) for v in values]
    max_sv = sum(scaled)
    # dp[sv] = minimum weight to reach scaled value sv
    inf = cap + 1
    dp = [inf] * (max_sv + 1)
    dp[0] = 0
    for w, sv in zip(weights, scaled):
        for s in range(max_sv, sv - 1, -1):
            nw = dp[s - sv] + w
            if nw < dp[s]:
                dp[s] = nw
    # Recover exact value via backtracking table? Use direct value tracking alongside weight
    dp_w = [inf] * (max_sv + 1)
    dp_v = [0] * (max_sv + 1)
    dp_w[0] = 0
    for w, v, sv in zip(weights, values, scaled):
        for s in range(max_sv, sv - 1, -1):
            nw = dp_w[s - sv] + w
            if nw <= cap and (nw < dp_w[s] or (nw == dp_w[s] and dp_v[s - sv] + v > dp_v[s])):
                dp_w[s] = nw
                dp_v[s] = dp_v[s - sv] + v
    return max(dp_v)
