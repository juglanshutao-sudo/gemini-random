"""Four 2D K-Means algorithms (V2 hardened: max_iter/batch_size validation, overflow-safe scaling)."""

import math
import random


def _sq_dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy


def _validate_inputs(points, k: int, max_iter: int) -> list[tuple[float, float]]:
    pts = [(float(x), float(y)) for x, y in points]
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError("max_iter must be an integer >= 1")
    if len(pts) < k:
        raise ValueError("Number of points must be >= k")
    for x, y in pts:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("Non-finite coordinate")
    return pts


def _scale_points(pts: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], float]:
    max_abs = max(max(abs(x), abs(y)) for x, y in pts)
    if max_abs > 1e100:
        s = max_abs
        return [(x / s, y / s) for x, y in pts], s
    return pts, 1.0


def compute_inertia(pts: list[tuple[float, float]], centers: list[tuple[float, float]], labels: list[int]) -> float:
    total = 0.0
    for p, c_idx in zip(pts, labels):
        d = math.hypot(p[0] - centers[c_idx][0], p[1] - centers[c_idx][1])
        total += d * d if d < 1e150 else float("inf")
    return total


def _init_random(pts: list[tuple[float, float]], k: int, rng: random.Random) -> list[tuple[float, float]]:
    return [pts[i] for i in rng.sample(range(len(pts)), k)]


def _init_kmeans_pp(pts: list[tuple[float, float]], k: int, rng: random.Random) -> list[tuple[float, float]]:
    n = len(pts)
    centers = [pts[rng.randrange(n)]]
    d2 = [_sq_dist(p, centers[0]) for p in pts]
    for _ in range(1, k):
        total = sum(d2)
        if total <= 0.0:
            centers.append(pts[rng.randrange(n)])
            continue
        r = rng.random() * total
        acc = 0.0
        chosen = n - 1
        for i, val in enumerate(d2):
            acc += val
            if acc >= r:
                chosen = i
                break
        c_new = pts[chosen]
        centers.append(c_new)
        for i, p in enumerate(pts):
            nd = _sq_dist(p, c_new)
            if nd < d2[i]:
                d2[i] = nd
    return centers


def _lloyd_loop(pts: list[tuple[float, float]], centers: list[tuple[float, float]], max_iter: int, scale: float):
    n = len(pts)
    k = len(centers)
    labels = [-1] * n
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        changed = False
        sx = [0.0] * k
        sy = [0.0] * k
        cnt = [0] * k
        for i, (px, py) in enumerate(pts):
            best_c = 0
            cx, cy = centers[0]
            best_d = (px - cx) ** 2 + (py - cy) ** 2
            for c in range(1, k):
                cx, cy = centers[c]
                d = (px - cx) ** 2 + (py - cy) ** 2
                if d < best_d:
                    best_d = d
                    best_c = c
            if labels[i] != best_c:
                labels[i] = best_c
                changed = True
            sx[best_c] += px
            sy[best_c] += py
            cnt[best_c] += 1
        if not changed:
            break
        new_centers = []
        for c in range(k):
            if cnt[c] > 0:
                new_centers.append((sx[c] / cnt[c], sy[c] / cnt[c]))
            else:
                new_centers.append(centers[c])
        centers = new_centers
    orig_centers = [(cx * scale, cy * scale) for cx, cy in centers]
    scaled_inertia = sum(_sq_dist(p, centers[c]) for p, c in zip(pts, labels))
    inertia = scaled_inertia * (scale * scale) if scale == 1.0 else (scaled_inertia * scale * scale if scaled_inertia < 1e300 / (scale * scale) else float("inf"))
    return orig_centers, labels, inertia, iters


def lloyd_random(points, k: int, max_iter: int = 30, seed: int = 0):
    pts = _validate_inputs(points, k, max_iter)
    spts, scale = _scale_points(pts)
    rng = random.Random(seed)
    centers = _init_random(spts, k, rng)
    return _lloyd_loop(spts, centers, max_iter, scale)


def kmeans_pp(points, k: int, max_iter: int = 30, seed: int = 0):
    pts = _validate_inputs(points, k, max_iter)
    spts, scale = _scale_points(pts)
    rng = random.Random(seed)
    centers = _init_kmeans_pp(spts, k, rng)
    return _lloyd_loop(spts, centers, max_iter, scale)


def elkan_kmeans_pp(points, k: int, max_iter: int = 30, seed: int = 0):
    """Exact triangle-inequality accelerated K-Means (Elkan 2003) initialized with K-Means++."""
    pts = _validate_inputs(points, k, max_iter)
    spts, scale = _scale_points(pts)
    rng = random.Random(seed)
    centers = _init_kmeans_pp(spts, k, rng)
    n = len(spts)

    lower = [[0.0] * k for _ in range(n)]
    upper = [0.0] * n
    labels = [0] * n
    for i, p in enumerate(spts):
        best_c = 0
        best_d = math.hypot(p[0] - centers[0][0], p[1] - centers[0][1])
        lower[i][0] = best_d
        for c in range(1, k):
            d = math.hypot(p[0] - centers[c][0], p[1] - centers[c][1])
            lower[i][c] = d
            if d < best_d:
                best_d = d
                best_c = c
        labels[i] = best_c
        upper[i] = best_d

    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        cc = [[0.0] * k for _ in range(k)]
        s_min = [math.inf] * k
        for c1 in range(k):
            for c2 in range(c1 + 1, k):
                d = math.hypot(centers[c1][0] - centers[c2][0], centers[c1][1] - centers[c2][1])
                cc[c1][c2] = cc[c2][c1] = d
                half = 0.5 * d
                if half < s_min[c1]:
                    s_min[c1] = half
                if half < s_min[c2]:
                    s_min[c2] = half

        changed = False
        for i, p in enumerate(spts):
            c_cur = labels[i]
            if upper[i] <= s_min[c_cur]:
                continue
            r_tight = True
            for c in range(k):
                if c == c_cur:
                    continue
                if upper[i] <= lower[i][c] or upper[i] <= 0.5 * cc[c_cur][c]:
                    continue
                if r_tight:
                    upper[i] = math.hypot(p[0] - centers[c_cur][0], p[1] - centers[c_cur][1])
                    lower[i][c_cur] = upper[i]
                    r_tight = False
                if upper[i] > lower[i][c] and upper[i] > 0.5 * cc[c_cur][c]:
                    d = math.hypot(p[0] - centers[c][0], p[1] - centers[c][1])
                    lower[i][c] = d
                    if d < upper[i]:
                        c_cur = c
                        labels[i] = c
                        upper[i] = d
                        changed = True

        sx = [0.0] * k
        sy = [0.0] * k
        cnt = [0] * k
        for (px, py), c in zip(spts, labels):
            sx[c] += px
            sy[c] += py
            cnt[c] += 1

        new_centers = []
        shift = [0.0] * k
        for c in range(k):
            nc = (sx[c] / cnt[c], sy[c] / cnt[c]) if cnt[c] > 0 else centers[c]
            shift[c] = math.hypot(nc[0] - centers[c][0], nc[1] - centers[c][1])
            new_centers.append(nc)
        centers = new_centers

        if not changed and max(shift) == 0.0:
            break

        for i in range(n):
            row = lower[i]
            for c in range(k):
                v = row[c] - shift[c]
                row[c] = v if v > 0.0 else 0.0
            upper[i] += shift[labels[i]]

    orig_centers = [(cx * scale, cy * scale) for cx, cy in centers]
    scaled_inertia = sum(_sq_dist(p, centers[c]) for p, c in zip(spts, labels))
    inertia = scaled_inertia * (scale * scale) if scale == 1.0 else (scaled_inertia * scale * scale if scaled_inertia < 1e300 / (scale * scale) else float("inf"))
    return orig_centers, labels, inertia, iters


def minibatch_kmeans(points, k: int, max_iter: int = 30, batch_size: int = 64, seed: int = 0):
    """Mini-Batch K-Means (Sculley 2010) initialized with K-Means++."""
    pts = _validate_inputs(points, k, max_iter)
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be an integer >= 1")
    spts, scale = _scale_points(pts)
    rng = random.Random(seed)
    centers = _init_kmeans_pp(spts, k, rng)
    n = len(spts)
    b = min(n, max(k, batch_size))
    counts = [0] * k

    for _ in range(max_iter):
        batch = [spts[rng.randrange(n)] for _ in range(b)]
        assigns = []
        for px, py in batch:
            best_c = 0
            cx, cy = centers[0]
            best_d = (px - cx) ** 2 + (py - cy) ** 2
            for c in range(1, k):
                cx, cy = centers[c]
                d = (px - cx) ** 2 + (py - cy) ** 2
                if d < best_d:
                    best_d = d
                    best_c = c
            assigns.append(best_c)
        for (px, py), c in zip(batch, assigns):
            counts[c] += 1
            eta = 1.0 / counts[c]
            cx, cy = centers[c]
            centers[c] = (cx + eta * (px - cx), cy + eta * (py - cy))

    labels = []
    for px, py in spts:
        best_c = 0
        cx, cy = centers[0]
        best_d = (px - cx) ** 2 + (py - cy) ** 2
        for c in range(1, k):
            cx, cy = centers[c]
            d = (px - cx) ** 2 + (py - cy) ** 2
            if d < best_d:
                best_d = d
                best_c = c
        labels.append(best_c)
    orig_centers = [(cx * scale, cy * scale) for cx, cy in centers]
    scaled_inertia = sum(_sq_dist(p, centers[c]) for p, c in zip(spts, labels))
    inertia = scaled_inertia * (scale * scale) if scale == 1.0 else (scaled_inertia * scale * scale if scaled_inertia < 1e300 / (scale * scale) else float("inf"))
    return orig_centers, labels, inertia, max_iter
