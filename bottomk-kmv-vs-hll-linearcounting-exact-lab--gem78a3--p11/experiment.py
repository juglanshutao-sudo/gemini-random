#!/usr/bin/env python3
"""
P11 Exploratory R&D: Bottom-k (KMV) vs HyperLogLog vs Linear Counting vs Exact HashSet
Equal-memory (~256 bytes) streaming distinct-count (F_0) cardinality estimation benchmark.
12 independent seeds (df=11, t_crit=2.201), paired t-tests, honest verdict.
"""
import hashlib
import json
import math
import os
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(1001, 1013))  # 12 seeds
T_CRIT_DF11 = 2.201
REGIMES = [
    ("small_N500", 500, 3000),
    ("medium_N5000", 5000, 20000),
    ("large_N50000", 50000, 120000),
]


def hash64(seed_salt: int, x: int) -> int:
    # Fast deterministic 64-bit SplitMix64 mixing
    z = (x ^ (seed_salt * 0x9E3779B97F4A7C15)) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (z ^ (z >> 31)) & 0xFFFFFFFFFFFFFFFF


class KMVBottomK:
    """Bottom-k (K-Minimum Values) with k=32 64-bit hashes (~256 bytes)."""
    def __init__(self, k=32):
        self.k = k
        self.vals = set()
        self.max_val = None

    def add(self, h: int):
        if len(self.vals) < self.k:
            self.vals.add(h)
            if len(self.vals) == self.k:
                self.max_val = max(self.vals)
        elif h < self.max_val and h not in self.vals:
            self.vals.remove(self.max_val)
            self.vals.add(h)
            self.max_val = max(self.vals)

    def estimate(self) -> float:
        if len(self.vals) < self.k:
            return float(len(self.vals))
        if not self.max_val:
            return float(len(self.vals))
        u_k = self.max_val / float(1 << 64)
        return (self.k - 1) / u_k


class HyperLogLog:
    """HyperLogLog with b=8 (m=256 1-byte registers = 256 bytes)."""
    def __init__(self, b=8):
        self.b = b
        self.m = 1 << b
        self.regs = bytearray(self.m)
        self.alpha = 0.7213 / (1.0 + 1.079 / self.m)

    def add(self, h: int):
        idx = h >> (64 - self.b)
        rem = h & ((1 << (64 - self.b)) - 1)
        if rem == 0:
            rho = 64 - self.b + 1
        else:
            rho = (64 - self.b) - rem.bit_length() + 1
        if rho > self.regs[idx]:
            self.regs[idx] = rho

    def estimate(self) -> float:
        inv_sum = sum(2.0 ** (-r) for r in self.regs)
        est = self.alpha * (self.m ** 2) / inv_sum
        if est <= 2.5 * self.m:
            zeros = self.regs.count(0)
            if zeros > 0:
                est = self.m * math.log(self.m / zeros)
        return est


class LinearCounting:
    """Linear Counting with 2048-bit bitarray (256 bytes)."""
    def __init__(self, m=2048):
        self.m = m
        self.bits = bytearray(m // 8)

    def add(self, h: int):
        idx = h % self.m
        self.bits[idx >> 3] |= (1 << (idx & 7))

    def estimate(self) -> float:
        ones = sum(bin(b).count("1") for b in self.bits)
        zeros = self.m - ones
        if zeros == 0:
            # Saturated: cap at m * ln(m)
            return self.m * math.log(self.m)
        return -self.m * math.log(zeros / self.m)


def paired_t_test(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    sd_d = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
    t_stat = mean_d / (sd_d / math.sqrt(len(diffs))) if sd_d > 1e-12 else 0.0
    return mean_d, sd_d, t_stat, abs(t_stat) > T_CRIT_DF11


def run_experiment():
    results = {}
    for rname, n_distinct, stream_len in REGIMES:
        rec = {m: {"ape": [], "ms": []} for m in ("KMV", "HLL", "LC", "Exact")}
        for seed in SEEDS:
            rng = random.Random(seed)
            # Generate stream with exact n_distinct unique elements + duplicates
            base_ids = list(range(n_distinct))
            stream = base_ids + [rng.randrange(n_distinct) for _ in range(stream_len - n_distinct)]
            rng.shuffle(stream)
            hashes = [hash64(seed, x) for x in stream]

            # KMV
            t0 = time.perf_counter()
            kmv = KMVBottomK(k=32)
            for h in hashes:
                kmv.add(h)
            e_kmv = kmv.estimate()
            rec["KMV"]["ms"].append((time.perf_counter() - t0) * 1000)
            rec["KMV"]["ape"].append(abs(e_kmv - n_distinct) / n_distinct * 100.0)

            # HLL
            t0 = time.perf_counter()
            hll = HyperLogLog(b=8)
            for h in hashes:
                hll.add(h)
            e_hll = hll.estimate()
            rec["HLL"]["ms"].append((time.perf_counter() - t0) * 1000)
            rec["HLL"]["ape"].append(abs(e_hll - n_distinct) / n_distinct * 100.0)

            # Linear Counting
            t0 = time.perf_counter()
            lc = LinearCounting(m=2048)
            for h in hashes:
                lc.add(h)
            e_lc = lc.estimate()
            rec["LC"]["ms"].append((time.perf_counter() - t0) * 1000)
            rec["LC"]["ape"].append(abs(e_lc - n_distinct) / n_distinct * 100.0)

            # Exact
            t0 = time.perf_counter()
            s = set(hashes)
            e_ex = len(s)
            rec["Exact"]["ms"].append((time.perf_counter() - t0) * 1000)
            rec["Exact"]["ape"].append(abs(e_ex - n_distinct) / n_distinct * 100.0)

        md, sd, t_stat, sig = paired_t_test(rec["KMV"]["ape"], rec["HLL"]["ape"])
        results[rname] = {
            "n_distinct": n_distinct,
            "stream_len": stream_len,
            "summary": {
                m: {
                    "mape_pct": round(statistics.mean(rec[m]["ape"]), 3),
                    "mape_sd": round(statistics.stdev(rec[m]["ape"]), 3),
                    "mean_ms": round(statistics.mean(rec[m]["ms"]), 3),
                }
                for m in ("KMV", "HLL", "LC", "Exact")
            },
            "paired_t_kmv_minus_hll_ape": {
                "mean_diff_pct": round(md, 3),
                "sd_diff_pct": round(sd, 3),
                "t_stat": round(t_stat, 3),
                "df": 11,
                "t_crit": T_CRIT_DF11,
                "significant": sig,
                "kmv_better": md < 0 and sig,
            },
        }

    # Evaluate hypothesis: H1 claims equal-byte (256B) KMV beats HLL on MAPE across regimes
    kmv_wins = sum(1 for r in results.values() if r["paired_t_kmv_minus_hll_ape"]["kmv_better"])
    hll_wins = sum(1 for r in results.values() if r["paired_t_kmv_minus_hll_ape"]["mean_diff_pct"] > 0 and r["paired_t_kmv_minus_hll_ape"]["significant"])
    if kmv_wins == len(REGIMES):
        verdict = "成立"
    elif kmv_wins > 0:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P11 Bottom-k (KMV) vs HyperLogLog vs Linear Counting vs Exact (256B budget)",
        "hypothesis": "在同等 256 字节内存预算下，Bottom-k (KMV, k=32) 在 500/5000/50000 基数流上的平均绝对百分比误差 (MAPE) 显著低于 HyperLogLog (m=256)。",
        "failure_criterion": "若 KMV 在全部测试基数区间均未能显著优于 HLL（即没有任何区间满足 mean_diff < 0 且 t < -2.201, df=11），且 HLL 误差显著更低，则主假设已否证。",
        "methodology_note": "HLL 本实验采用 1-byte/register (m=256, 256B)；若采用工业级 6-bit 紧凑打包 HLL，同 256B 预算可容纳更多寄存器使误差进一步下降；Exact HashSet 计时反映 CPython 内置 set() 的 C 层吞吐，仅供参考。",
        "verdict": verdict,
        "kmv_significant_wins": kmv_wins,
        "hll_significant_wins": hll_wins,
        "regimes": results,
    }
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    # Plot benchmark_plot.png
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    labels = ["N=500", "N=5,000", "N=50,000"]
    x = list(range(len(labels)))
    w = 0.25
    kmv_m = [results[r[0]]["summary"]["KMV"]["mape_pct"] for r in REGIMES]
    hll_m = [results[r[0]]["summary"]["HLL"]["mape_pct"] for r in REGIMES]
    lc_m = [results[r[0]]["summary"]["LC"]["mape_pct"] for r in REGIMES]

    axes[0].bar([i - w for i in x], kmv_m, width=w, label="KMV (k=32, 256B)", color="#ef4444")
    axes[0].bar(x, hll_m, width=w, label="HLL (m=256, 256B)", color="#3b82f6")
    axes[0].bar([i + w for i in x], lc_m, width=w, label="Linear Counting (2048b)", color="#10b981")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_ylabel("Mean Absolute Percentage Error (MAPE %)")
    axes[0].set_title("Cardinality Estimation Error (256B Budget, 12 Seeds)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)

    kmv_t = [results[r[0]]["summary"]["KMV"]["mean_ms"] for r in REGIMES]
    hll_t = [results[r[0]]["summary"]["HLL"]["mean_ms"] for r in REGIMES]
    lc_t = [results[r[0]]["summary"]["LC"]["mean_ms"] for r in REGIMES]
    ex_t = [results[r[0]]["summary"]["Exact"]["mean_ms"] for r in REGIMES]
    axes[1].plot(x, kmv_t, marker="o", label="KMV", color="#ef4444", linewidth=2)
    axes[1].plot(x, hll_t, marker="s", label="HLL", color="#3b82f6", linewidth=2)
    axes[1].plot(x, lc_t, marker="^", label="Linear Counting", color="#10b981", linewidth=2)
    axes[1].plot(x, ex_t, marker="d", label="Exact HashSet", color="#64748b", linestyle="--")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("Ingestion Time (ms)")
    axes[1].set_title("Stream Ingestion Latency across Cardinalities")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P11 Equal-Memory Cardinality Estimation — Verdict: {verdict_en} (HLL beats KMV on {hll_wins}/3 regimes)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(base_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict}, hll_wins={hll_wins}/3, kmv_wins={kmv_wins}/3")
    for rname, rdata in results.items():
        s = rdata["summary"]
        pt = rdata["paired_t_kmv_minus_hll_ape"]
        print(f"  {rname}: KMV={s['KMV']['mape_pct']}% HLL={s['HLL']['mape_pct']}% LC={s['LC']['mape_pct']}% | t={pt['t_stat']} (sig={pt['significant']})")


if __name__ == "__main__":
    run_experiment()
