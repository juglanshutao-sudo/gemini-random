"""1D Bin Packing: Next-Fit, First-Fit, First-Fit Decreasing (FFD), Best-Fit Decreasing (BFD), Harmonic-k."""
import math
import numpy as np

def generate_items(n: int, dist: str, seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    if dist == "uniform":
        return rng.uniform(0.05, 0.95, size=n).tolist()
    if dist == "bimodal":
        a = rng.uniform(0.51, 0.75, size=n // 2)
        b = rng.uniform(0.15, 0.45, size=n - n // 2)
        arr = np.concatenate([a, b])
        rng.shuffle(arr)
        return arr.tolist()
    if dist == "triplets":
        # Classic FFD stress distribution near 1/3
        return rng.uniform(0.25, 0.50, size=n).tolist()
    raise ValueError(dist)

def lower_bound_l1(items: list[float], cap: float = 1.0) -> int:
    return int(math.ceil(sum(items) / cap - 1e-12))

def pack_next_fit(items: list[float], cap: float = 1.0) -> int:
    if not items:
        return 0
    bins = 1
    rem = cap
    for w in items:
        if w <= rem + 1e-12:
            rem -= w
        else:
            bins += 1
            rem = cap - w
    return bins

def pack_first_fit(items: list[float], cap: float = 1.0) -> int:
    bins: list[float] = []
    for w in items:
        placed = False
        for i in range(len(bins)):
            if bins[i] + w <= cap + 1e-12:
                bins[i] += w
                placed = True
                break
        if not placed:
            bins.append(w)
    return len(bins)

def pack_ffd(items: list[float], cap: float = 1.0) -> int:
    return pack_first_fit(sorted(items, reverse=True), cap)

def pack_bfd(items: list[float], cap: float = 1.0) -> int:
    bins: list[float] = []
    for w in sorted(items, reverse=True):
        best_i = -1
        best_rem = cap + 1.0
        for i, used in enumerate(bins):
            rem = cap - used - w
            if rem >= -1e-12 and rem < best_rem:
                best_rem = rem
                best_i = i
        if best_i >= 0:
            bins[best_i] += w
        else:
            bins.append(w)
    return len(bins)

def pack_harmonic_k(items: list[float], k: int = 10, cap: float = 1.0) -> int:
    """Lee & Lee (1985) online Harmonic-k bin packing."""
    open_bins: dict[int, list[float]] = {c: [] for c in range(1, k + 1)}
    for w in items:
        x = w / cap
        if x <= 1.0 / k:
            cls = k
        else:
            cls = min(k - 1, max(1, int(math.floor(1.0 / x))))
        bins = open_bins[cls]
        if bins and bins[-1] + w <= cap + 1e-12:
            bins[-1] += w
        else:
            bins.append(w)
    return sum(len(b) for b in open_bins.values())
