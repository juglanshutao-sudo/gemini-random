"""Reservoir Sampling Scaling Lab: Vitter Algorithm R, Algorithm L, and Weighted A-Res."""
from __future__ import annotations
import heapq
import json
import os
import math
import random
import time
from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple


@dataclass
class SampleStats:
    algorithm: str
    n: int
    k: int
    rng_calls: int
    elapsed_ms: float
    sample: List[int]


def algorithm_r(n: int, k: int, rng: random.Random) -> SampleStats:
    """Vitter Algorithm R: O(n) time, n-k RNG calls."""
    t0 = time.perf_counter()
    reservoir = list(range(k))
    calls = 0
    for i in range(k, n):
        j = rng.randrange(i + 1)
        calls += 1
        if j < k:
            reservoir[j] = i
    return SampleStats("Vitter-R", n, k, calls, (time.perf_counter() - t0) * 1000.0, reservoir)


def algorithm_l(n: int, k: int, rng: random.Random) -> SampleStats:
    """Li (1994) Algorithm L: O(k(1 + log(n/k))) geometric-skip reservoir sampling."""
    t0 = time.perf_counter()
    reservoir = list(range(k))
    calls = 0
    u0 = rng.random()
    calls += 1
    w = math.exp(math.log(max(u0, 1e-15)) / k)
    i = k - 1
    while True:
        u1 = rng.random()
        calls += 1
        skip = int(math.floor(math.log(max(u1, 1e-15)) / math.log(max(1.0 - w, 1e-15))))
        i += skip + 1
        if i >= n:
            break
        idx = rng.randrange(k)
        u2 = rng.random()
        calls += 2
        reservoir[idx] = i
        w *= math.exp(math.log(max(u2, 1e-15)) / k)
    return SampleStats("Algorithm-L", n, k, calls, (time.perf_counter() - t0) * 1000.0, reservoir)


def weighted_a_res(weights: Sequence[float], k: int, rng: random.Random) -> SampleStats:
    """Efraimidis-Spirakis A-Res weighted reservoir sampling using a min-heap of size k."""
    t0 = time.perf_counter()
    n = len(weights)
    heap: List[Tuple[float, int]] = []
    calls = 0
    for i, w in enumerate(weights):
        u = max(rng.random(), 1e-15)
        calls += 1
        # Use log-key ln(u)/w to avoid underflow for large weights
        key = math.log(u) / max(w, 1e-15)
        if len(heap) < k:
            heapq.heappush(heap, (key, i))
        elif key > heap[0][0]:
            heapq.heapreplace(heap, (key, i))
    sample = [idx for _, idx in heap]
    return SampleStats("Weighted-A-Res", n, k, calls, (time.perf_counter() - t0) * 1000.0, sample)


def chi_squared_uniformity(algo_fn, n: int = 200, k: int = 20, trials: int = 2000, seed: int = 42) -> float:
    """Compute Pearson chi-squared statistic across item inclusion frequencies."""
    rng = random.Random(seed)
    counts = [0] * n
    for _ in range(trials):
        res = algo_fn(n, k, rng)
        for item in res.sample:
            counts[item] += 1
    expected = trials * k / n
    return sum((c - expected) ** 2 / expected for c in counts)


def run_benchmark(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ns = [5_000, 20_000, 50_000, 150_000, 400_000]
    k = 64
    rows = []
    for n in ns:
        r_res = algorithm_r(n, k, random.Random(100 + n))
        l_res = algorithm_l(n, k, random.Random(200 + n))
        weights = [1.0 + (i % 7) * 0.5 for i in range(n)]
        a_res = weighted_a_res(weights, k, random.Random(300 + n))
        rows.append({
            "n": n, "k": k,
            "r_ms": round(r_res.elapsed_ms, 3), "r_calls": r_res.rng_calls,
            "l_ms": round(l_res.elapsed_ms, 3), "l_calls": l_res.rng_calls,
            "ares_ms": round(a_res.elapsed_ms, 3), "ares_calls": a_res.rng_calls,
            "speedup_l_over_r": round(r_res.elapsed_ms / max(l_res.elapsed_ms, 1e-4), 2),
            "rng_reduction_ratio": round(r_res.rng_calls / max(l_res.rng_calls, 1), 1),
        })

    chi2_r = round(chi_squared_uniformity(algorithm_r, n=100, k=10, trials=1500, seed=7), 2)
    chi2_l = round(chi_squared_uniformity(algorithm_l, n=100, k=10, trials=1500, seed=7), 2)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=140)
    x = [r["n"] for r in rows]
    axes[0].loglog(x, [r["r_ms"] for r in rows], "o-", lw=2, label="Vitter Algorithm R")
    axes[0].loglog(x, [r["l_ms"] for r in rows], "s-", lw=2, label="Algorithm L (Geometric Skip)")
    axes[0].loglog(x, [r["ares_ms"] for r in rows], "^--", lw=1.8, label="Weighted A-Res (Min-Heap)")
    axes[0].set_title("Wall-Clock Runtime vs Stream Size (k=64)")
    axes[0].set_xlabel("Stream length n")
    axes[0].set_ylabel("Runtime (ms)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].loglog(x, [r["r_calls"] for r in rows], "o-", lw=2, label="Algorithm R RNG calls")
    axes[1].loglog(x, [r["l_calls"] for r in rows], "s-", lw=2, label="Algorithm L RNG calls")
    axes[1].set_title(f"RNG Calls Scaling (Uniformity chi2: R={chi2_r}, L={chi2_l})")
    axes[1].set_xlabel("Stream length n")
    axes[1].set_ylabel("PRNG calls")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"k": k, "chi2_uniformity_df99": {"Vitter-R": chi2_r, "Algorithm-L": chi2_l}, "scaling": rows}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_benchmark(out), indent=2))
