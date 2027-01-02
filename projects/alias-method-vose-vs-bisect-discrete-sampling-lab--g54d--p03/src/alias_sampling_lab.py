"""Discrete Categorical Sampling Lab: Vose Alias Method vs Bisect CDF vs Rejection."""
from __future__ import annotations
import bisect
import json
import os
import random
import time
from typing import List, Sequence


class VoseAliasSampler:
    """Vose's O(K) build, O(1) query discrete distribution sampler."""
    def __init__(self, weights: Sequence[float]):
        n = len(weights)
        total = float(sum(weights))
        if n == 0 or total <= 0:
            raise ValueError("weights must be non-empty with positive sum")
        self.n = n
        self.prob = [0.0] * n
        self.alias = [0] * n
        scaled = [w * n / total for w in weights]
        small = [i for i, p in enumerate(scaled) if p < 1.0]
        large = [i for i, p in enumerate(scaled) if p >= 1.0]
        while small and large:
            s = small.pop()
            l = large.pop()
            self.prob[s] = scaled[s]
            self.alias[s] = l
            scaled[l] = (scaled[l] + scaled[s]) - 1.0
            if scaled[l] < 1.0:
                small.append(l)
            else:
                large.append(l)
        for idx in large + small:
            self.prob[idx] = 1.0
            self.alias[idx] = idx

    def sample_many(self, m: int, rng: random.Random) -> List[int]:
        n, prob, alias = self.n, self.prob, self.alias
        out = [0] * m
        for t in range(m):
            i = rng.randrange(n)
            out[t] = i if rng.random() < prob[i] else alias[i]
        return out


class BisectCDFSampler:
    """O(K) build, O(log K) binary search over cumulative distribution."""
    def __init__(self, weights: Sequence[float]):
        total = float(sum(weights))
        cdf = []
        acc = 0.0
        for w in weights:
            acc += w / total
            cdf.append(acc)
        cdf[-1] = 1.0
        self.cdf = cdf

    def sample_many(self, m: int, rng: random.Random) -> List[int]:
        cdf = self.cdf
        return [bisect.bisect_left(cdf, rng.random()) for _ in range(m)]


class RejectionSampler:
    """O(1) build, O(K * max(p)) expected query via uniform envelope rejection."""
    def __init__(self, weights: Sequence[float]):
        mx = max(weights)
        self.n = len(weights)
        self.norm = [w / mx for w in weights]

    def sample_many(self, m: int, rng: random.Random) -> List[int]:
        n, norm = self.n, self.norm
        out = [0] * m
        for t in range(m):
            while True:
                i = rng.randrange(n)
                if rng.random() < norm[i]:
                    out[t] = i
                    break
        return out


def total_variation_distance(weights: Sequence[float], samples: Sequence[int]) -> float:
    total = sum(weights)
    probs = [w / total for w in weights]
    counts = [0] * len(weights)
    for s in samples:
        counts[s] += 1
    m = len(samples)
    return 0.5 * sum(abs(counts[i] / m - probs[i]) for i in range(len(weights)))


def run_benchmark(out_dir: str) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ks = [16, 64, 256, 1024, 4096]
    m_queries = 40_000
    rows = []
    for k in ks:
        # Zipf(s=1.1) skewed distribution
        weights = [1.0 / ((i + 1) ** 1.1) for i in range(k)]

        t0 = time.perf_counter()
        vose = VoseAliasSampler(weights)
        v_build = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        v_s = vose.sample_many(m_queries, random.Random(100 + k))
        v_query = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        bs = BisectCDFSampler(weights)
        b_build = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        b_s = bs.sample_many(m_queries, random.Random(200 + k))
        b_query = (time.perf_counter() - t0) * 1000.0

        # Rejection on smaller K or capped queries to keep runtime bounded
        rj = RejectionSampler(weights)
        rj_m = 4_000 if k >= 1024 else m_queries
        t0 = time.perf_counter()
        _ = rj.sample_many(rj_m, random.Random(300 + k))
        r_query = ((time.perf_counter() - t0) * 1000.0) * (m_queries / rj_m)

        rows.append({
            "K": k,
            "vose_build_ms": round(v_build, 3), "vose_query_ms": round(v_query, 2),
            "bisect_build_ms": round(b_build, 3), "bisect_query_ms": round(b_query, 2),
            "rejection_est_query_ms": round(r_query, 2),
            "vose_tvd": round(total_variation_distance(weights, v_s), 5),
            "bisect_tvd": round(total_variation_distance(weights, b_s), 5),
        })

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=140)
    x = [r["K"] for r in rows]
    axes[0].loglog(x, [r["vose_query_ms"] for r in rows], "o-", lw=2, label="Vose Alias O(1)")
    axes[0].loglog(x, [r["bisect_query_ms"] for r in rows], "s-", lw=2, label="Bisect CDF O(log K)")
    axes[0].loglog(x, [r["rejection_est_query_ms"] for r in rows], "^--", lw=2, label="Rejection (Zipf s=1.1)")
    axes[0].set_title(f"Query Time for {m_queries:,} Draws vs Vocabulary Size K")
    axes[0].set_xlabel("Categories K")
    axes[0].set_ylabel("Query Runtime (ms)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(x, [r["vose_build_ms"] for r in rows], "o-", lw=2, label="Vose Build O(K)")
    axes[1].plot(x, [r["bisect_build_ms"] for r in rows], "s-", lw=2, label="Bisect CDF Build O(K)")
    axes[1].set_xscale("log")
    axes[1].set_title("Table Construction Overhead vs K")
    axes[1].set_xlabel("Categories K")
    axes[1].set_ylabel("Build Time (ms)")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "output.png"))
    plt.close(fig)

    summary = {"m_queries": m_queries, "distribution": "Zipf(s=1.1)", "scaling": rows}
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


if __name__ == "__main__":
    out = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run_benchmark(out), indent=2))
