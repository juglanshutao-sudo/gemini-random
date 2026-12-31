"""Linear Assignment Problem (LAP) solvers (V2 Hardened):
1. Greedy minimum-edge heuristic
2. Bertsekas epsilon-scaling Auction algorithm (scale-invariant eps_min)
3. Hungarian / Kuhn-Munkres O(n^3) with NumPy-vectorized slack/dual updates (apples-to-apples!)
4. Jonker-Volgenant (LAPJV) O(n^3) with column reduction, reduction transfer & Dijkstra augmentation
"""
from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Tuple
import numpy as np


@dataclass
class LAPResult:
    method: str
    assignment: np.ndarray
    total_cost: float
    wall_time_ms: float
    valid_bijection: bool


def _validate(cost: np.ndarray, assign: np.ndarray) -> Tuple[bool, float]:
    n = cost.shape[0]
    ok = (len(assign) == n) and (len(set(int(x) for x in assign)) == n) and all(0 <= int(x) < n for x in assign)
    total = float(sum(cost[i, int(assign[i])] for i in range(n))) if ok else float("inf")
    return ok, total


def solve_greedy(cost: np.ndarray) -> LAPResult:
    t0 = time.perf_counter()
    n = cost.shape[0]
    flat_idx = np.argsort(cost, axis=None)
    row_used = np.zeros(n, dtype=bool)
    col_used = np.zeros(n, dtype=bool)
    assign = np.full(n, -1, dtype=int)
    matched = 0
    for idx in flat_idx:
        r, c = divmod(int(idx), n)
        if not row_used[r] and not col_used[c]:
            row_used[r] = True
            col_used[c] = True
            assign[r] = c
            matched += 1
            if matched == n:
                break
    ok, total = _validate(cost, assign)
    return LAPResult("Greedy", assign, total, (time.perf_counter() - t0) * 1000.0, ok)


def solve_hungarian(cost: np.ndarray) -> LAPResult:
    """O(n^3) Hungarian / Kuhn-Munkres with NumPy-vectorized inner slack & dual updates."""
    t0 = time.perf_counter()
    n = cost.shape[0]
    if n == 1:
        assign = np.array([0], dtype=int)
        return LAPResult("Hungarian", assign, float(cost[0, 0]), (time.perf_counter() - t0) * 1000.0, True)
    C = cost.astype(np.float64, copy=False)
    u = np.zeros(n + 1, dtype=np.float64)
    v = np.zeros(n + 1, dtype=np.float64)
    p = np.zeros(n + 1, dtype=int)
    way = np.zeros(n + 1, dtype=int)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = np.full(n + 1, np.inf)
        used = np.zeros(n + 1, dtype=bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            cur = C[i0 - 1] - u[i0] - v[1:]
            unvis = ~used[1:]
            better = unvis & (cur < minv[1:])
            minv[1:][better] = cur[better]
            way[1:][better] = j0
            # Find minimum slack among unvisited columns
            unvis_idx = np.where(unvis)[0] + 1
            j1 = int(unvis_idx[int(np.argmin(minv[unvis_idx]))])
            delta = float(minv[j1])
            u[p[used]] += delta
            v[used] -= delta
            minv[~used] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    assign = np.zeros(n, dtype=int)
    for j in range(1, n + 1):
        assign[p[j] - 1] = j - 1
    ok, total = _validate(cost, assign)
    return LAPResult("Hungarian", assign, total, (time.perf_counter() - t0) * 1000.0, ok)


def solve_lapjv(cost: np.ndarray) -> LAPResult:
    """Jonker-Volgenant (LAPJV) with column reduction, reduction transfer & Dijkstra augmentation."""
    t0 = time.perf_counter()
    n = cost.shape[0]
    if n == 1:
        assign = np.array([0], dtype=int)
        return LAPResult("LAPJV", assign, float(cost[0, 0]), (time.perf_counter() - t0) * 1000.0, True)
    C = cost.astype(np.float64, copy=False)
    v = np.min(C, axis=0)
    colsol = np.full(n, -1, dtype=int)
    rowsol = np.full(n, -1, dtype=int)
    matches = np.zeros(n, dtype=int)

    for j in range(n - 1, -1, -1):
        i_min = int(np.argmin(C[:, j]))
        v[j] = C[i_min, j]
        matches[i_min] += 1
        if rowsol[i_min] == -1:
            rowsol[i_min] = j
            colsol[j] = i_min

    for i in range(n):
        if matches[i] == 1:
            j1 = rowsol[i]
            reduced = C[i] - v
            reduced[j1] = np.inf
            min2 = float(np.min(reduced))
            v[j1] -= min2 - (C[i, j1] - v[j1])

    free_rows = [i for i in range(n) if rowsol[i] == -1]
    for _ in range(2):
        new_free = []
        for i in free_rows:
            reduced = C[i] - v
            j1 = int(np.argmin(reduced))
            u1 = float(reduced[j1])
            reduced[j1] = np.inf
            j2 = int(np.argmin(reduced))
            u2 = float(reduced[j2])
            if u1 < u2:
                v[j1] -= (u2 - u1)
            elif colsol[j1] != -1:
                j1 = j2
            i0 = colsol[j1]
            if i0 != -1:
                if u1 < u2:
                    new_free.append(i0)
                else:
                    new_free.append(i)
                    continue
            rowsol[i] = j1
            colsol[j1] = i
        free_rows = new_free

    for f in free_rows:
        d = C[f] - v
        pred = np.full(n, f, dtype=int)
        visited = np.zeros(n, dtype=bool)
        end_j = -1
        while True:
            unvis = np.where(~visited)[0]
            min_idx = unvis[int(np.argmin(d[unvis]))]
            min_val = float(d[min_idx])
            visited[min_idx] = True
            if colsol[min_idx] == -1:
                end_j = int(min_idx)
                break
            i = colsol[min_idx]
            h = C[i, min_idx] - v[min_idx] - min_val
            cand = C[i] - v - h
            mask = (~visited) & (cand < d)
            d[mask] = cand[mask]
            pred[mask] = i

        v[visited] += d[visited] - d[end_j]
        j = end_j
        while True:
            i = int(pred[j])
            colsol[j] = i
            j_prev = rowsol[i]
            rowsol[i] = j
            if i == f:
                break
            j = j_prev

    ok, total = _validate(cost, rowsol)
    return LAPResult("LAPJV", rowsol, total, (time.perf_counter() - t0) * 1000.0, ok)


def solve_auction(cost: np.ndarray, scale_factor: float = 5.0, max_rounds: int = 200000) -> LAPResult:
    """Bertsekas epsilon-scaling Auction algorithm (scale-invariant eps_min)."""
    t0 = time.perf_counter()
    n = cost.shape[0]
    if n == 1:
        assign = np.array([0], dtype=int)
        return LAPResult("Auction", assign, float(cost[0, 0]), (time.perf_counter() - t0) * 1000.0, True)
    val = -cost.astype(np.float64)
    c_span = float(np.max(cost) - np.min(cost))
    if c_span <= 1e-30:
        assign = np.arange(n, dtype=int)
        ok, total = _validate(cost, assign)
        return LAPResult("Auction", assign, total, (time.perf_counter() - t0) * 1000.0, ok)

    eps = c_span / 4.0
    eps_min = c_span / (n * 1000.0)
    prices = np.zeros(n, dtype=np.float64)
    assign = np.full(n, -1, dtype=int)

    while True:
        assign.fill(-1)
        col_owner = np.full(n, -1, dtype=int)
        unassigned = list(range(n))
        rounds = 0
        while unassigned and rounds < max_rounds:
            rounds += 1
            i = unassigned.pop()
            margins = val[i] - prices
            j1 = int(np.argmax(margins))
            v1 = float(margins[j1])
            margins[j1] = -np.inf
            v2 = float(np.max(margins))
            bid = (v1 - v2) + eps
            prices[j1] += bid
            prev = col_owner[j1]
            if prev != -1:
                assign[prev] = -1
                unassigned.append(prev)
            assign[i] = j1
            col_owner[j1] = i
        if eps <= eps_min or rounds >= max_rounds:
            break
        eps = max(eps / scale_factor, eps_min)

    ok, total = _validate(cost, assign)
    return LAPResult("Auction", assign, total, (time.perf_counter() - t0) * 1000.0, ok)


def cost_uniform(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.uniform(0.0, 1000.0, size=(n, n))


def cost_euclidean_2d(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    a = rng.random((n, 2)) * 100.0
    b = rng.random((n, 2)) * 100.0
    diff = a[:, None, :] - b[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=2))


def cost_near_tied_int(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.integers(100, 115, size=(n, n)).astype(np.float64)
