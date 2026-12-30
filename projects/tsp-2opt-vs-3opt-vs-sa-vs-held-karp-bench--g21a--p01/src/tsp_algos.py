"""Euclidean TSP algorithms: Exact Held-Karp DP, MST 2-Approx, NN + 2-opt, 2-opt + Or-opt, Simulated Annealing."""
from __future__ import annotations

import math
import numpy as np


def gen_tsp_coords(n: int, seed: int, clustered: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if not clustered:
        return rng.uniform(0.0, 1.0, size=(n, 2))
    n_clusters = max(2, min(5, n // 4))
    centers = rng.uniform(0.15, 0.85, size=(n_clusters, 2))
    assign = rng.integers(0, n_clusters, size=n)
    pts = centers[assign] + rng.normal(0.0, 0.06, size=(n, 2))
    return np.clip(pts, 0.0, 1.0)


def dist_matrix(coords: np.ndarray) -> np.ndarray:
    diff = coords[:, None, :] - coords[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=-1))


def tour_length(D: np.ndarray, tour: list[int]) -> float:
    n = len(tour)
    return float(sum(D[tour[i], tour[(i + 1) % n]] for i in range(n)))


def held_karp_exact(D: np.ndarray) -> tuple[float, list[int]]:
    """Exact O(n^2 2^n) Held-Karp Dynamic Programming for TSP (starts/ends at city 0)."""
    n = D.shape[0]
    if n <= 1:
        return 0.0, list(range(n))
    if n > 18:
        raise ValueError("Held-Karp DP restricted to n <= 18")
    size = 1 << (n - 1)
    dp = np.full((size, n - 1), np.inf, dtype=np.float64)
    parent = np.full((size, n - 1), -1, dtype=np.int32)
    for i in range(n - 1):
        dp[1 << i, i] = D[0, i + 1]
    for mask in range(1, size):
        # Iterate over set bits
        for last in range(n - 1):
            if not (mask & (1 << last)):
                continue
            cur = dp[mask, last]
            if not math.isfinite(cur):
                continue
            rem = ((size - 1) ^ mask)
            nxt_mask = rem
            while nxt_mask:
                lsb = nxt_mask & -nxt_mask
                nxt = lsb.bit_length() - 1
                nm = mask | lsb
                cand = cur + D[last + 1, nxt + 1]
                if cand < dp[nm, nxt]:
                    dp[nm, nxt] = cand
                    parent[nm, nxt] = last
                nxt_mask ^= lsb
    full = size - 1
    best_cost = float("inf")
    best_last = -1
    for last in range(n - 1):
        c = dp[full, last] + D[last + 1, 0]
        if c < best_cost:
            best_cost = float(c)
            best_last = last
    tour = [0]
    rev = []
    mask = full
    cur = best_last
    while cur != -1:
        rev.append(cur + 1)
        prev = int(parent[mask, cur])
        mask ^= (1 << cur)
        cur = prev
    tour.extend(reversed(rev))
    return best_cost, tour


def mst_2approx(D: np.ndarray) -> tuple[float, list[int]]:
    """Prim MST + DFS preorder tour (metric 2-approximation)."""
    n = D.shape[0]
    in_mst = [False] * n
    key = [float("inf")] * n
    par = [-1] * n
    key[0] = 0.0
    for _ in range(n):
        u = min((i for i in range(n) if not in_mst[i]), key=lambda i: key[i])
        in_mst[u] = True
        for v in range(n):
            if not in_mst[v] and D[u, v] < key[v]:
                key[v] = float(D[u, v])
                par[v] = u
    adj = [[] for _ in range(n)]
    for v in range(1, n):
        adj[par[v]].append(v)
    tour = []
    stack = [0]
    while stack:
        u = stack.pop()
        tour.append(u)
        for v in reversed(adj[u]):
            stack.append(v)
    return tour_length(D, tour), tour


def nearest_neighbor(D: np.ndarray, start: int = 0) -> list[int]:
    n = D.shape[0]
    vis = [False] * n
    tour = [start]
    vis[start] = True
    cur = start
    for _ in range(n - 1):
        nxt = min((j for j in range(n) if not vis[j]), key=lambda j: D[cur, j])
        vis[nxt] = True
        tour.append(nxt)
        cur = nxt
    return tour


def two_opt_improve(D: np.ndarray, tour: list[int]) -> list[int]:
    n = len(tour)
    t = list(tour)
    improved = True
    while improved:
        improved = False
        for i in range(n - 1):
            a, b = t[i], t[i + 1]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, d = t[j], t[(j + 1) % n]
                if D[a, c] + D[b, d] + 1e-12 < D[a, b] + D[c, d]:
                    t[i + 1:j + 1] = reversed(t[i + 1:j + 1])
                    improved = True
                    break
            if improved:
                break
    return t


def tsp_2opt(D: np.ndarray) -> tuple[float, list[int]]:
    t = two_opt_improve(D, nearest_neighbor(D, 0))
    return tour_length(D, t), t


def tsp_or_opt(D: np.ndarray) -> tuple[float, list[int]]:
    """2-opt + Or-opt (relocating chains of length 1, 2, 3 — structured 3-opt subset)."""
    t = two_opt_improve(D, nearest_neighbor(D, 0))
    n = len(t)
    improved = True
    while improved:
        improved = False
        for seg_len in (1, 2, 3):
            if seg_len >= n - 2:
                continue
            for i in range(n):
                if i + seg_len >= n:
                    continue
                seg = t[i:i + seg_len]
                rem = t[:i] + t[i + seg_len:]
                m = len(rem)
                prev_c = t[(i - 1) % n]
                next_c = t[(i + seg_len) % n]
                old_edges = D[prev_c, seg[0]] + D[seg[-1], next_c] - D[prev_c, next_c]
                best_gain = 1e-12
                best_pos = -1
                best_rev = False
                for pos in range(m):
                    u, v = rem[pos], rem[(pos + 1) % m]
                    # Forward insertion
                    new_edges = D[u, seg[0]] + D[seg[-1], v] - D[u, v]
                    if old_edges - new_edges > best_gain:
                        best_gain = old_edges - new_edges
                        best_pos = pos
                        best_rev = False
                    # Reversed insertion
                    if seg_len > 1:
                        new_rev = D[u, seg[-1]] + D[seg[0], v] - D[u, v]
                        if old_edges - new_rev > best_gain:
                            best_gain = old_edges - new_rev
                            best_pos = pos
                            best_rev = True
                if best_pos != -1:
                    ins = list(reversed(seg)) if best_rev else seg
                    t = rem[:best_pos + 1] + ins + rem[best_pos + 1:]
                    t = two_opt_improve(D, t)
                    improved = True
                    break
            if improved:
                break
    return tour_length(D, t), t


def tsp_simulated_annealing(D: np.ndarray, seed: int = 0, steps: int = 2500) -> tuple[float, list[int]]:
    rng = np.random.default_rng(seed)
    n = D.shape[0]
    t = nearest_neighbor(D, 0)
    cur_len = tour_length(D, t)
    best_t = list(t)
    best_len = cur_len
    t0, t1 = 0.5, 1e-4
    for s in range(steps):
        temp = t0 * ((t1 / t0) ** (s / max(steps - 1, 1)))
        i = int(rng.integers(0, n - 1))
        j = int(rng.integers(i + 1, n))
        if i == 0 and j == n - 1:
            continue
        a, b = t[i], t[i + 1]
        c, d = t[j], t[(j + 1) % n]
        delta = (D[a, c] + D[b, d]) - (D[a, b] + D[c, d])
        if delta < 0.0 or rng.random() < math.exp(-delta / max(temp, 1e-12)):
            t[i + 1:j + 1] = reversed(t[i + 1:j + 1])
            cur_len += delta
            if cur_len < best_len:
                best_len = cur_len
                best_t = list(t)
    return tour_length(D, best_t), best_t
