"""Euclidean TSP exact & heuristic solvers (V2)."""

from __future__ import annotations

import math
import numpy as np


def distance_matrix(coords: np.ndarray) -> np.ndarray:
    coords = np.asarray(coords, dtype=np.float64)
    if coords.ndim != 2 or coords.shape[1] != 2:
        raise ValueError("coords must have shape (n, 2)")
    diff = coords[:, None, :] - coords[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=-1))


def tour_length(D: np.ndarray, tour: list[int]) -> float:
    n = len(tour)
    if n <= 1:
        return 0.0
    return float(sum(D[tour[i], tour[(i + 1) % n]] for i in range(n)))


def held_karp_exact(D: np.ndarray) -> tuple[float, list[int]]:
    """Exact Held-Karp bitmask DP for TSP anchored at vertex 0."""
    n = D.shape[0]
    if n == 0:
        return 0.0, []
    if n == 1:
        return 0.0, [0]
    if n == 2:
        return float(D[0, 1] + D[1, 0]), [0, 1]
    if n > 18:
        raise ValueError("Held-Karp limited to n <= 18")

    m = n - 1
    size = 1 << m
    dp = np.full((size, m), np.inf, dtype=np.float64)
    parent = np.full((size, m), -1, dtype=np.int32)

    for i in range(m):
        dp[1 << i, i] = D[0, i + 1]

    for mask in range(1, size):
        for last in range(m):
            if not (mask & (1 << last)):
                continue
            cur = dp[mask, last]
            if not np.isfinite(cur):
                continue
            rem = ((size - 1) ^ mask)
            while rem:
                bit = rem & -rem
                nxt = bit.bit_length() - 1
                rem ^= bit
                nmask = mask | bit
                cand = cur + D[last + 1, nxt + 1]
                if cand < dp[nmask, nxt]:
                    dp[nmask, nxt] = cand
                    parent[nmask, nxt] = last

    full = size - 1
    best_cost = np.inf
    best_last = 0
    for last in range(m):
        cand = dp[full, last] + D[last + 1, 0]
        if cand < best_cost:
            best_cost = cand
            best_last = last

    rev = []
    mask = full
    last = best_last
    while last != -1:
        rev.append(last + 1)
        prev = int(parent[mask, last])
        mask ^= 1 << last
        last = prev
    tour = [0] + list(reversed(rev))
    return float(best_cost), tour


def mst_2approx(D: np.ndarray) -> tuple[float, list[int]]:
    """Prim MST + preorder DFS 2-approximation for metric TSP."""
    n = D.shape[0]
    if n <= 1:
        return 0.0, list(range(n))
    in_mst = [False] * n
    key = [math.inf] * n
    par = [-1] * n
    key[0] = 0.0
    adj: list[list[int]] = [[] for _ in range(n)]

    for _ in range(n):
        u = min((i for i in range(n) if not in_mst[i]), key=lambda i: key[i])
        in_mst[u] = True
        if par[u] != -1:
            adj[par[u]].append(u)
            adj[u].append(par[u])
        for v in range(n):
            if not in_mst[v] and D[u, v] < key[v]:
                key[v] = float(D[u, v])
                par[v] = u

    visited = [False] * n
    tour: list[int] = []
    stack = [0]
    while stack:
        u = stack.pop()
        if visited[u]:
            continue
        visited[u] = True
        tour.append(u)
        for v in reversed(adj[u]):
            if not visited[v]:
                stack.append(v)
    return tour_length(D, tour), tour


def nearest_neighbor(D: np.ndarray, start: int = 0) -> list[int]:
    n = D.shape[0]
    if n <= 1:
        return list(range(n))
    unvisited = set(range(n))
    unvisited.remove(start)
    tour = [start]
    cur = start
    while unvisited:
        nxt = min(unvisited, key=lambda v: D[cur, v])
        unvisited.remove(nxt)
        tour.append(nxt)
        cur = nxt
    return tour


def two_opt_improve(D: np.ndarray, tour: list[int]) -> list[int]:
    n = len(tour)
    if n <= 3:
        return list(tour)
    t = list(tour)
    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            a, b = t[i], t[i + 1]
            dab = D[a, b]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, d = t[j], t[(j + 1) % n]
                if D[a, c] + D[b, d] + 1e-12 < dab + D[c, d]:
                    t[i + 1 : j + 1] = reversed(t[i + 1 : j + 1])
                    improved = True
                    break
            if improved:
                break
    return t


def tsp_2opt(D: np.ndarray) -> tuple[float, list[int]]:
    n = D.shape[0]
    if n <= 1:
        return 0.0, list(range(n))
    t = two_opt_improve(D, nearest_neighbor(D, 0))
    return tour_length(D, t), t


def tsp_or_opt(D: np.ndarray) -> tuple[float, list[int]]:
    """2-opt + cyclic Or-opt (relocating chains of length 1..3, forward/reversed)."""
    n = D.shape[0]
    if n <= 3:
        t = list(range(n))
        return tour_length(D, t), t
    t = two_opt_improve(D, nearest_neighbor(D, 0))
    improved = True
    while improved:
        improved = False
        for seg_len in (1, 2, 3):
            if seg_len >= n - 1:
                continue
            for i in range(n):
                seg = [t[(i + k) % n] for k in range(seg_len)]
                rem_idx = [(i + seg_len + k) % n for k in range(n - seg_len)]
                rest = [t[idx] for idx in rem_idx]
                prev_i = t[(i - 1) % n]
                after_i = t[(i + seg_len) % n]
                rem_gain = D[prev_i, seg[0]] + D[seg[-1], after_i] - D[prev_i, after_i]

                best_delta = -1e-12
                best_new: list[int] | None = None
                m_rest = len(rest)
                for pos in range(m_rest):
                    u = rest[pos]
                    v = rest[(pos + 1) % m_rest]
                    d_uv = D[u, v]
                    # Forward insertion
                    delta_f = D[u, seg[0]] + D[seg[-1], v] - d_uv - rem_gain
                    if delta_f < best_delta:
                        best_delta = delta_f
                        best_new = rest[: pos + 1] + seg + rest[pos + 1 :]
                    if seg_len > 1:
                        delta_r = D[u, seg[-1]] + D[seg[0], v] - d_uv - rem_gain
                        if delta_r < best_delta:
                            best_delta = delta_r
                            best_new = rest[: pos + 1] + list(reversed(seg)) + rest[pos + 1 :]
                if best_new is not None:
                    t = best_new
                    improved = True
                    break
            if improved:
                break
        if improved:
            t = two_opt_improve(D, t)
    return tour_length(D, t), t


def tsp_simulated_annealing(
    D: np.ndarray,
    steps: int | None = None,
    seed: int = 0,
    t0: float | None = None,
    t1: float = 1e-4,
) -> tuple[float, list[int]]:
    """Simulated Annealing with 2-opt moves, size-scaled step budget & adaptive t0."""
    n = D.shape[0]
    if n <= 2:
        t = list(range(n))
        return tour_length(D, t), t
    rng = np.random.default_rng(seed)
    t = nearest_neighbor(D, 0)
    cur_len = tour_length(D, t)
    if t0 is None:
        # Adaptive initial temperature scaled to mean tour edge length
        mean_edge = cur_len / max(n, 1)
        t0 = max(mean_edge * 0.8, 1e-4)
    if steps is None:
        steps = max(1200, min(20000, 4 * n * n))

    best_t = list(t)
    best_len = cur_len
    ratio = t1 / t0
    for s in range(steps):
        temp = t0 * (ratio ** (s / max(steps - 1, 1)))
        i = int(rng.integers(0, n - 1))
        j = int(rng.integers(i + 1, n))
        if i == 0 and j == n - 1:
            j -= 1
            if j <= i:
                continue
        a, b = t[i], t[i + 1]
        c, d = t[j], t[(j + 1) % n]
        delta = (D[a, c] + D[b, d]) - (D[a, b] + D[c, d])
        if delta < 0.0 or rng.random() < math.exp(-delta / max(temp, 1e-12)):
            t[i + 1 : j + 1] = reversed(t[i + 1 : j + 1])
            cur_len += delta
            if cur_len < best_len - 1e-12:
                best_len = cur_len
                best_t = list(t)
        if (s + 1) % 500 == 0:
            cur_len = tour_length(D, t)
    return tour_length(D, best_t), best_t
