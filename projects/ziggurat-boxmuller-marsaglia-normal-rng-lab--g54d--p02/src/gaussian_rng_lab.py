"""Gaussian Sampling Lab: Box-Muller vs Marsaglia Polar vs 128-Layer Ziggurat."""
from __future__ import annotations
import json
import os
import math
import random
import time
from typing import List, Tuple
import numpy as np


def box_muller(n: int, rng: random.Random) -> Tuple[List[float], int]:
    out: List[float] = []
    calls = 0
    while len(out) < n:
        u1 = max(rng.random(), 1e-15)
        u2 = rng.random()
        calls += 2
        r = math.sqrt(-2.0 * math.log(u1))
        theta = 2.0 * math.pi * u2
        out.append(r * math.cos(theta))
        if len(out) < n:
            out.append(r * math.sin(theta))
    return out, calls


def marsaglia_polar(n: int, rng: random.Random) -> Tuple[List[float], int]:
    out: List[float] = []
    calls = 0
    while len(out) < n:
        u = 2.0 * rng.random() - 1.0
        v = 2.0 * rng.random() - 1.0
        calls += 2
        s = u * u + v * v
        if s == 0.0 or s >= 1.0:
            continue
        f = math.sqrt(-2.0 * math.log(s) / s)
        out.append(u * f)
        if len(out) < n:
            out.append(v * f)
    return out, calls


class ZigguratNormal:
    """128-layer Marsaglia-Tsang Ziggurat sampler for N(0, 1)."""
    def __init__(self, layers: int = 128):
        self.n = layers
        # Standard Ziggurat constants for N=128
        r = 3.442619855899
        v = 9.91256303526217e-3
        self.x = [0.0] * (layers + 1)
        self.y = [0.0] * (layers + 1)
        self.x[layers] = r
        self.y[layers] = math.exp(-0.5 * r * r)
        self.x[layers - 1] = r
        self.y[layers - 1] = self.y[layers]
        for i in range(layers - 2, 0, -1):
            yi = self.y[i + 1] + v / self.x[i + 1]
            self.y[i] = yi
            self.x[i] = math.sqrt(-2.0 * math.log(yi))
        self.x[0] = 0.0
        self.y[0] = 1.0
        self.r = r
        self.v = v
        self.tail_x0 = v / self.y[layers]

    def sample(self, n: int, rng: random.Random) -> Tuple[List[float], int, int]:
        out: List[float] = []
        calls = 0
        fast_hits = 0
        xs, ys = self.x, self.y
        layers = self.n
        r = self.r
        while len(out) < n:
            idx = rng.randrange(layers)
            u = 2.0 * rng.random() - 1.0
            calls += 2
            if idx == layers - 1:
                # Base layer + tail
                x = u * self.tail_x0
                if abs(x) < r:
                    out.append(x)
                    fast_hits += 1
                    continue
                # Marsaglia tail algorithm
                while True:
                    a = -math.log(max(rng.random(), 1e-15)) / r
                    b = -math.log(max(rng.random(), 1e-15))
                    calls += 2
                    if 2.0 * b >= a * a:
                        out.append(r + a if u > 0 else -(r + a))
                        break
            else:
                x = u * xs[idx + 1]
                if abs(x) < xs[idx]:
                    out.append(x)
                    fast_hits += 1
                    continue
                y = ys[idx + 1] + rng.random() * (ys[idx] - ys[idx + 1])
                calls += 1
                if y < math.exp(-0.5 * x * x):
                    out.append(x)
        return out, calls, fast_hits


def ks_statistic_standard_normal(samples: List[float]) -> float:
    arr = np.sort(np.asarray(samples, dtype=np.float64))
    n = len(arr)
    cdf = 0.5 * (1.0 + np.vectorize(math.erf)(arr / math.sqrt(2.0)))
    emp_hi = np.arange(1, n + 1) / n
    emp_lo = np.arange(0, n) / n
    return float(max(np.max(np.abs(emp_hi - cdf)), np.max(np.abs(cdf - emp_lo))))


def run_benchmark(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    zig = ZigguratNormal(128)
    sizes = [10_000, 30_000, 80_000, 200_000]
    rows = []
    for n in sizes:
        t0 = time.perf_counter()
        bm, bm_c = box_muller(n, random.Random(10 + n))
        bm_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        mp, mp_c = marsaglia_polar(n, random.Random(20 + n))
        mp_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        zg, zg_c, fast_hits = zig.sample(n, random.Random(30 + n))
        zg_ms = (time.perf_counter() - t0) * 1000.0

        rows.append({
            "n": n,
            "box_muller_ms": round(bm_ms, 2), "box_muller_calls": bm_c,
            "marsaglia_ms": round(mp_ms, 2), "marsaglia_calls": mp_c,
            "ziggurat_ms": round(zg_ms, 2), "ziggurat_calls": zg_c,
            "ziggurat_fast_path_pct": round(100.0 * fast_hits / n, 2),
        })

    # Distribution & KS check on 30k samples
    s_bm, _ = box_muller(30_000, random.Random(99))
    s_mp, _ = marsaglia_polar(30_000, random.Random(100))
    s_zg, _, fh = zig.sample(30_000, random.Random(101))
    ks = {
        "Box-Muller": round(ks_statistic_standard_normal(s_bm), 5),
        "Marsaglia-Polar": round(ks_statistic_standard_normal(s_mp), 5),
        "Ziggurat-128": round(ks_statistic_standard_normal(s_zg), 5),
    }

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=140)
    x = [r["n"] for r in rows]
    axes[0].plot(x, [r["box_muller_ms"] for r in rows], "o-", lw=2, label="Box-Muller")
    axes[0].plot(x, [r["marsaglia_ms"] for r in rows], "s-", lw=2, label="Marsaglia Polar")
    axes[0].plot(x, [r["ziggurat_ms"] for r in rows], "^-", lw=2, label="Ziggurat-128")
    axes[0].set_title("Gaussian Sampling Runtime Scaling (Pure Python)")
    axes[0].set_xlabel("Samples n")
    axes[0].set_ylabel("Runtime (ms)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    grid = np.linspace(-4.2, 4.2, 200)
    pdf = np.exp(-0.5 * grid * grid) / math.sqrt(2.0 * math.pi)
    axes[1].hist(s_zg, bins=60, density=True, alpha=0.55, color="#2563eb", label=f"Ziggurat-128 (KS={ks['Ziggurat-128']})")
    axes[1].plot(grid, pdf, "k-", lw=2, label="Exact N(0,1) PDF")
    axes[1].set_title(f"Ziggurat Empirical Fit (Fast-path={100.0*fh/30000:.2f}%)")
    axes[1].set_xlabel("x")
    axes[1].set_ylabel("Density")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"ks_stat_n30000": ks, "ziggurat_fast_path_pct": round(100.0 * fh / 30000.0, 2), "scaling": rows}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_benchmark(out), indent=2))
