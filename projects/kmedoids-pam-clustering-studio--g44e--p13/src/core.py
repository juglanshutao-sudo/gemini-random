"""Exact Partitioning Around Medoids (PAM: BUILD + SWAP) clustering with L1/L2/Cosine metrics & Silhouette."""
from __future__ import annotations

import math
from typing import Callable, Sequence


def _validate_points(points: Sequence[Sequence[float]]) -> list[tuple[float, ...]]:
    if not points:
        raise ValueError("points must be non-empty")
    dim = len(points[0])
    if dim == 0:
        raise ValueError("points must have dimension >= 1")
    out: list[tuple[float, ...]] = []
    for pt in points:
        if len(pt) != dim:
            raise ValueError("all points must share identical dimension")
        row = []
        for c in pt:
            if isinstance(c, bool) or not isinstance(c, (int, float)):
                raise TypeError("coordinates must be numeric")
            fc = float(c)
            if not math.isfinite(fc):
                raise ValueError("coordinates must be finite")
            row.append(fc)
        out.append(tuple(row))
    return out


def _dist_fn(metric: str) -> Callable[[tuple[float, ...], tuple[float, ...]], float]:
    if metric == "l2":
        return lambda a, b: math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
    if metric == "l1":
        return lambda a, b: sum(abs(x - y) for x, y in zip(a, b))
    if metric == "cosine":
        def cos_d(a, b):
            na = math.sqrt(sum(x * x for x in a))
            nb = math.sqrt(sum(y * y for y in b))
            if na == 0.0 or nb == 0.0:
                return 1.0
            sim = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / (na * nb)))
            return 1.0 - sim
        return cos_d
    raise ValueError(f"unsupported metric: {metric}")


def pairwise_distances(points: list[tuple[float, ...]], metric: str = "l2") -> list[list[float]]:
    fn = _dist_fn(metric)
    n = len(points)
    d = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            val = fn(points[i], points[j])
            d[i][j] = val
            d[j][i] = val
    return d


def pam_cluster(points: Sequence[Sequence[float]], k: int, metric: str = "l2", max_iter: int = 100) -> dict:
    """Run Kaufman & Rousseeuw PAM (BUILD + SWAP) returning medoid indices, labels, total cost, and silhouette."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k must be an int")
    pts = _validate_points(points)
    n = len(pts)
    if k < 1 or k > n:
        raise ValueError(f"k must satisfy 1 <= k <= {n}")
    d = pairwise_distances(pts, metric=metric)

    # BUILD phase
    first = min(range(n), key=lambda i: sum(d[i]))
    medoids = [first]
    while len(medoids) < k:
        best_cand = -1
        best_gain = -1.0
        for cand in range(n):
            if cand in medoids:
                continue
            gain = 0.0
            for j in range(n):
                dj = min(d[j][m] for m in medoids)
                diff = dj - d[j][cand]
                if diff > 0.0:
                    gain += diff
            if gain > best_gain:
                best_gain = gain
                best_cand = cand
        medoids.append(best_cand)

    def assign(meds: list[int]) -> tuple[list[int], float]:
        labels = []
        cost = 0.0
        for i in range(n):
            best_m = min(range(len(meds)), key=lambda idx: d[i][meds[idx]])
            labels.append(best_m)
            cost += d[i][meds[best_m]]
        return labels, cost

    # SWAP phase
    labels, best_cost = assign(medoids)
    for _ in range(max_iter):
        improved = False
        best_swap = None
        for mi in range(k):
            for cand in range(n):
                if cand in medoids:
                    continue
                trial = list(medoids)
                trial[mi] = cand
                _, trial_cost = assign(trial)
                if trial_cost + 1e-12 < best_cost:
                    best_cost = trial_cost
                    best_swap = trial
                    improved = True
        if not improved or best_swap is None:
            break
        medoids = best_swap
        labels, best_cost = assign(medoids)

    sil = silhouette_score(d, labels, k)
    return {
        "medoids": medoids,
        "labels": labels,
        "cost": best_cost,
        "silhouette": sil,
    }


def silhouette_score(d: list[list[float]], labels: list[int], k: int) -> float:
    """Compute mean Silhouette coefficient across all points (0.0 if k <= 1)."""
    n = len(labels)
    if k <= 1 or n <= 1:
        return 0.0
    clusters = [[] for _ in range(k)]
    for i, c in enumerate(labels):
        clusters[c].append(i)
    scores = []
    if sum(1 for cl in clusters if cl) < 2:
        return 0.0
    for i in range(n):
        ci = labels[i]
        own = clusters[ci]
        if len(own) <= 1:
            scores.append(0.0)
            continue
        a_i = sum(d[i][j] for j in own if j != i) / (len(own) - 1)
        b_i = min(
            sum(d[i][j] for j in cl) / len(cl)
            for idx, cl in enumerate(clusters)
            if idx != ci and cl
        )
        denom = max(a_i, b_i)
        scores.append((b_i - a_i) / denom if denom > 0 else 0.0)
    return sum(scores) / n
