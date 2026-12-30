#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): Streaming Distinct-Count Estimators — HyperLogLog vs K-Minimum Values (KMV) vs Linear Counting.

Preregistered Hypotheses:
- H1 (Large-Cardinality Equal-Memory Accuracy, N=50,000, budget=256 bytes): At equal 256-byte memory
  (HLL: m=256 1-byte registers; KMV: k=32 8-byte uint64 hashes; Linear Counting: 2048 bits), HyperLogLog
  achieves <= 8% mean relative error and outperforms KMV by >= 40% lower error, while Linear Counting
  saturates catastrophically (>= 80% error).
- H2 (Small-Cardinality Regime, N=500, budget=256 bytes): On N=500 distinct items, Linear Counting
  outperforms both raw-harmonic HLL (without small-range correction) and KMV, achieving <= 3% relative error.
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def splitmix64_vec(arr: np.ndarray, salt: np.uint64) -> np.ndarray:
    """Deterministic 64-bit hash mixing via SplitMix64."""
    z = (arr.astype(np.uint64) + salt) & np.uint64(0xFFFFFFFFFFFFFFFF)
    z = ((z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    z = ((z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    return z ^ (z >> np.uint64(31))


class StreamingHLL:
    """Single-pass streaming HyperLogLog using m=2^p 1-byte registers (256 bytes at p=8)."""

    def __init__(self, p: int = 8) -> None:
        self.p = p
        self.m = 1 << p
        self.regs = bytearray(self.m)
        self.mask = (1 << (64 - p)) - 1

    def add_hash(self, h: int) -> None:
        b = h >> (64 - self.p)
        rem = h & self.mask
        rho = (64 - self.p - rem.bit_length() + 1) if rem != 0 else (64 - self.p + 1)
        if rho > self.regs[b]:
            self.regs[b] = rho

    def estimate(self, small_range_correction: bool = True) -> float:
        m = self.m
        alpha = 0.7213 / (1.0 + 1.079 / m)
        denom = sum(2.0 ** (-r) for r in self.regs)
        est = alpha * (m * m) / denom
        if small_range_correction and est <= 2.5 * m:
            zeros = self.regs.count(0)
            if zeros > 0:
                est = m * math.log(m / zeros)
        return est


class StreamingKMV:
    """Single-pass streaming K-Minimum Values using an O(k) max-heap (k=32 -> 256 bytes of uint64 hashes)."""

    def __init__(self, k: int = 32) -> None:
        self.k = k
        self.heap: list[int] = []  # stores -h so heap[0] is -max_smallest
        self.in_heap: set[int] = set()

    def add_hash(self, h: int) -> None:
        if h in self.in_heap:
            return
        if len(self.heap) < self.k:
            heapq.heappush(self.heap, -h)
            self.in_heap.add(h)
        elif h < -self.heap[0]:
            evicted = -heapq.heapreplace(self.heap, -h)
            self.in_heap.remove(evicted)
            self.in_heap.add(h)

    def estimate(self) -> float:
        if len(self.heap) < self.k:
            return float(len(self.heap))
        kth = -self.heap[0]
        u_k = kth / float(1 << 64)
        return (self.k - 1) / max(1e-18, u_k)


class StreamingLinearCounting:
    """Single-pass streaming Linear Counting using an exact 256-byte (2048-bit) bitset."""

    def __init__(self, n_bits: int = 2048) -> None:
        self.n_bits = n_bits
        self.bits = bytearray((n_bits + 7) // 8)

    def add_hash(self, h: int) -> None:
        pos = h % self.n_bits
        self.bits[pos >> 3] |= 1 << (pos & 7)

    def zero_bits(self) -> int:
        ones = sum(b.bit_count() for b in self.bits)
        return self.n_bits - ones

    def is_saturated(self) -> bool:
        return self.zero_bits() == 0

    def estimate(self) -> float:
        zeros = self.zero_bits()
        if zeros <= 0:
            # Saturated: finite clamp = m * ln(m) (~15,615.2 for m=2048)
            return self.n_bits * math.log(self.n_bits)
        return -self.n_bits * math.log(zeros / self.n_bits)


def run_experiment(n_seeds: int = 12) -> dict:
    regimes = [("small_N500", 500), ("large_N50000", 50000)]
    methods = ["HLL_Corrected", "HLL_Raw", "KMV_k32", "LinearCounting_2048b"]
    rel_errs = {r: {m: [] for m in methods} for r, _ in regimes}
    lc_saturated = {r: 0 for r, _ in regimes}

    for rname, N in regimes:
        items = np.arange(1, N + 1, dtype=np.uint64)
        for seed in range(n_seeds):
            salt = np.uint64((0x9E3779B97F4A7C15 * (seed + 1412)) & 0xFFFFFFFFFFFFFFFF)
            hashes = splitmix64_vec(items, salt)

            hll = StreamingHLL(p=8)
            kmv = StreamingKMV(k=32)
            lc = StreamingLinearCounting(n_bits=2048)
            for h_val in hashes.tolist():
                hll.add_hash(h_val)
                kmv.add_hash(h_val)
                lc.add_hash(h_val)

            if lc.is_saturated():
                lc_saturated[rname] += 1

            e_hll = hll.estimate(small_range_correction=True)
            e_raw = hll.estimate(small_range_correction=False)
            e_kmv = kmv.estimate()
            e_lc = lc.estimate()

            for m, est in [
                ("HLL_Corrected", e_hll),
                ("HLL_Raw", e_raw),
                ("KMV_k32", e_kmv),
                ("LinearCounting_2048b", e_lc),
            ]:
                rel_errs[rname][m].append(abs(est - N) / N * 100.0)

    summary: dict = {
        "config": {
            "n_seeds": n_seeds,
            "memory_bytes": 256,
            "streaming_single_pass": True,
            "lc_max_clamped_est": round(2048 * math.log(2048), 2),
        },
        "regimes": {},
    }
    for rname, _ in regimes:
        summary["regimes"][rname] = {
            m: {
                "mean_rel_err_pct": round(float(np.mean(rel_errs[rname][m])), 2),
                "std_rel_err_pct": round(float(np.std(rel_errs[rname][m], ddof=1)), 2),
            }
            for m in methods
        }
        summary["regimes"][rname]["lc_saturation_rate_pct"] = round(lc_saturated[rname] / n_seeds * 100.0, 1)

    l_hll = summary["regimes"]["large_N50000"]["HLL_Corrected"]["mean_rel_err_pct"]
    l_kmv = summary["regimes"]["large_N50000"]["KMV_k32"]["mean_rel_err_pct"]
    l_lc = summary["regimes"]["large_N50000"]["LinearCounting_2048b"]["mean_rel_err_pct"]
    s_lc = summary["regimes"]["small_N500"]["LinearCounting_2048b"]["mean_rel_err_pct"]
    s_raw = summary["regimes"]["small_N500"]["HLL_Raw"]["mean_rel_err_pct"]
    s_kmv = summary["regimes"]["small_N500"]["KMV_k32"]["mean_rel_err_pct"]

    summary["derived"] = {
        "h1_hll_large_err_pct": l_hll,
        "h1_hll_err_cut_vs_kmv_large_pct": round((1.0 - l_hll / max(1e-9, l_kmv)) * 100.0, 2),
        "h1_lc_large_err_pct": l_lc,
        "h1_lc_large_saturation_rate_pct": summary["regimes"]["large_N50000"]["lc_saturation_rate_pct"],
        "h2_lc_small_err_pct": s_lc,
        "h2_hll_raw_small_err_pct": s_raw,
        "h2_kmv_small_err_pct": s_kmv,
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    regimes = ["small_N500", "large_N50000"]
    r_lbl = ["Small Cardinality\n(N = 500, 256 B)", "Large Cardinality\n(N = 50,000, 256 B)"]
    methods = [
        ("HLL_Corrected", "#2563eb", "HyperLogLog (Corrected)"),
        ("HLL_Raw", "#60a5fa", "HyperLogLog (Raw)"),
        ("KMV_k32", "#f59e0b", "KMV (k = 32)"),
        ("LinearCounting_2048b", "#dc2626", "Linear Counting (2048b)"),
    ]
    x = np.arange(len(regimes))
    w = 0.20
    fig, ax = plt.subplots(figsize=(10.6, 4.8), dpi=140)
    max_y = 0.0
    for idx, (m, col, lbl) in enumerate(methods):
        ys = [summary["regimes"][r][m]["mean_rel_err_pct"] for r in regimes]
        es = [summary["regimes"][r][m]["std_rel_err_pct"] for r in regimes]
        max_y = max(max_y, max(y + e for y, e in zip(ys, es)))
        bars = ax.bar(x + (idx - 1.5) * w, ys, w, yerr=es, capsize=2.5, color=col, label=lbl)
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2.0, y + e + max_y * 0.02, f"{y:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax.set_ylim(0, max_y * 1.24)
    ax.set_xticks(x)
    ax.set_xticklabels(r_lbl)
    ax.set_ylabel("Mean Absolute Relative Error (%)")
    ax.set_title("Single-Pass Streaming Sketches at Equal 256-Byte Budget (12 Seeds)", fontsize=10.4, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.3, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    # Verify streaming accuracy and exact duplicate invariance across all 3 sketches
    items = np.arange(1, 5001, dtype=np.uint64)
    hashes = splitmix64_vec(items, np.uint64(42)).tolist()
    hll1, hll2 = StreamingHLL(8), StreamingHLL(8)
    kmv1, kmv2 = StreamingKMV(32), StreamingKMV(32)
    lc1, lc2 = StreamingLinearCounting(2048), StreamingLinearCounting(2048)
    for h in hashes:
        hll1.add_hash(h); kmv1.add_hash(h); lc1.add_hash(h)
        hll2.add_hash(h); hll2.add_hash(h)
        kmv2.add_hash(h); kmv2.add_hash(h)
        lc2.add_hash(h); lc2.add_hash(h)
    assert hll1.estimate() == hll2.estimate()
    assert kmv1.estimate() == kmv2.estimate()
    assert lc1.estimate() == lc2.estimate()
    est = hll1.estimate(small_range_correction=True)
    assert abs(est - 5000) / 5000 < 0.25, f"HLL out of range: {est}"
    print(f"cardinality_lab self-test: PASS (true=5000, streaming HLL={est:.1f}, duplicate-invariant verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
