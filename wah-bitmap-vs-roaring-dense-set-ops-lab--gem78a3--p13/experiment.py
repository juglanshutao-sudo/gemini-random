#!/usr/bin/env python3
"""
P13 Exploratory R&D: WAH (Word-Aligned Hybrid) Compressed Bitmap vs Roaring Bitmap vs Dense Bitset vs Sorted Array
Memory footprint & set-intersection (A ∩ B) benchmark across 3 regimes, 12 seeds (df=11, t_crit=2.201).
"""
import json
import math
import os
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3001, 3013))
T_CRIT_DF11 = 2.201
UNIVERSE = 262144  # 2^18 bits = 32 KB dense bitset


class WAHBitmap:
    """31-bit literal / 31-bit fill-run WAH compressed bitmap."""
    def __init__(self, words):
        self.words = words  # list of 32-bit ints

    @classmethod
    def from_sorted(cls, vals, universe=UNIVERSE):
        n_blocks = (universe + 30) // 31
        blocks = [0] * n_blocks
        for v in vals:
            blocks[v // 31] |= (1 << (v % 31))
        words = []
        i = 0
        while i < n_blocks:
            b = blocks[i]
            if b == 0 or b == 0x7FFFFFFF:
                bit = 1 if b else 0
                run = 1
                while i + run < n_blocks and blocks[i + run] == b and run < 0x3FFFFFFF:
                    run += 1
                words.append(0x80000000 | (bit << 30) | run)
                i += run
            else:
                words.append(b)
                i += 1
        return cls(words)

    def bytes_size(self):
        return len(self.words) * 4

    def intersect_count(self, other):
        # Direct word-aligned compressed intersection without full decompression
        i = j = 0
        w1, w2 = self.words, other.words
        n1, n2 = len(w1), len(w2)
        rem1 = rem2 = 0
        fill1 = fill2 = False
        bit1 = bit2 = 0
        lit1 = lit2 = 0
        cnt = 0

        def load1():
            nonlocal i, rem1, fill1, bit1, lit1
            w = w1[i]; i += 1
            if w & 0x80000000:
                fill1 = True; bit1 = (w >> 30) & 1; rem1 = w & 0x3FFFFFFF
            else:
                fill1 = False; lit1 = w; rem1 = 1

        def load2():
            nonlocal j, rem2, fill2, bit2, lit2
            w = w2[j]; j += 1
            if w & 0x80000000:
                fill2 = True; bit2 = (w >> 30) & 1; rem2 = w & 0x3FFFFFFF
            else:
                fill2 = False; lit2 = w; rem2 = 1

        if n1 == 0 or n2 == 0:
            return 0
        load1(); load2()
        while True:
            step = rem1 if rem1 < rem2 else rem2
            if fill1 and fill2:
                if bit1 and bit2:
                    cnt += step * 31
            elif fill1:
                if bit1:
                    cnt += lit2.bit_count()
            elif fill2:
                if bit2:
                    cnt += lit1.bit_count()
            else:
                cnt += (lit1 & lit2).bit_count()
            rem1 -= step
            rem2 -= step
            if rem1 == 0:
                if i >= n1: break
                load1()
            if rem2 == 0:
                if j >= n2: break
                load2()
        return cnt


class RoaringLite:
    """16-bit high-key chunked container: sorted array if <=4096 else 8KB bitset."""
    def __init__(self, chunks):
        self.chunks = chunks  # {hi: ("arr", list) | ("bmp", int)}

    @classmethod
    def from_sorted(cls, vals):
        buckets = {}
        for v in vals:
            hi, lo = v >> 16, v & 0xFFFF
            buckets.setdefault(hi, []).append(lo)
        chunks = {}
        for hi, arr in buckets.items():
            if len(arr) <= 4096:
                chunks[hi] = ("arr", arr)
            else:
                bmp = 0
                for x in arr:
                    bmp |= (1 << x)
                chunks[hi] = ("bmp", bmp)
        return cls(chunks)

    def bytes_size(self):
        sz = len(self.chunks) * 8  # container header overhead
        for kind, data in self.chunks.values():
            sz += len(data) * 2 if kind == "arr" else 8192
        return sz

    def intersect_count(self, other):
        cnt = 0
        for hi, (k1, d1) in self.chunks.items():
            if hi not in other.chunks:
                continue
            k2, d2 = other.chunks[hi]
            if k1 == "arr" and k2 == "arr":
                i = j = 0
                n1, n2 = len(d1), len(d2)
                while i < n1 and j < n2:
                    if d1[i] == d2[j]:
                        cnt += 1; i += 1; j += 1
                    elif d1[i] < d2[j]:
                        i += 1
                    else:
                        j += 1
            elif k1 == "bmp" and k2 == "bmp":
                cnt += (d1 & d2).bit_count()
            else:
                arr, bmp = (d1, d2) if k1 == "arr" else (d2, d1)
                for x in arr:
                    if (bmp >> x) & 1:
                        cnt += 1
        return cnt


def dense_from_sorted(vals):
    b = 0
    for v in vals:
        b |= (1 << v)
    return b


def gen_set(regime, rng):
    if regime == "clustered_1pct":
        # ~2600 elements in 8 tight bursty runs
        s = set()
        for _ in range(8):
            start = rng.randrange(0, UNIVERSE - 400)
            for k in range(330):
                s.add(start + k)
        return sorted(s)
    elif regime == "uniform_sparse_1pct":
        return sorted(rng.sample(range(UNIVERSE), 2600))
    else:
        # dense 40%
        return sorted(rng.sample(range(UNIVERSE), int(UNIVERSE * 0.40)))


def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = statistics.mean(d)
    sd = statistics.stdev(d)
    deterministic = sd <= 1e-12
    if deterministic:
        if abs(m) <= 1e-12:
            return m, sd, 0.0, False, True
        return m, sd, math.copysign(999.0, m), True, True
    t = m / (sd / math.sqrt(len(d)))
    return m, sd, t, abs(t) > T_CRIT_DF11, False


def run_experiment():
    regimes = ["clustered_1pct", "uniform_sparse_1pct", "dense_40pct"]
    results = {}
    for reg in regimes:
        mem = {m: [] for m in ("WAH", "Roaring", "Dense", "SortedArr")}
        ms = {m: [] for m in ("WAH", "Roaring", "Dense", "SortedArr")}
        for seed in SEEDS:
            rng = random.Random(seed)
            a = gen_set(reg, rng)
            b = gen_set(reg, rng)
            exact = len(set(a) & set(b))

            w_a, w_b = WAHBitmap.from_sorted(a), WAHBitmap.from_sorted(b)
            r_a, r_b = RoaringLite.from_sorted(a), RoaringLite.from_sorted(b)
            d_a, d_b = dense_from_sorted(a), dense_from_sorted(b)

            mem["WAH"].append((w_a.bytes_size() + w_b.bytes_size()) / 2.0)
            mem["Roaring"].append((r_a.bytes_size() + r_b.bytes_size()) / 2.0)
            mem["Dense"].append(UNIVERSE / 8.0)
            mem["SortedArr"].append((len(a) + len(b)) * 4.0 / 2.0)

            t0 = time.perf_counter()
            c_w = w_a.intersect_count(w_b)
            ms["WAH"].append((time.perf_counter() - t0) * 1000)
            assert c_w == exact

            t0 = time.perf_counter()
            c_r = r_a.intersect_count(r_b)
            ms["Roaring"].append((time.perf_counter() - t0) * 1000)
            assert c_r == exact

            t0 = time.perf_counter()
            c_d = (d_a & d_b).bit_count()
            ms["Dense"].append((time.perf_counter() - t0) * 1000)
            assert c_d == exact

            t0 = time.perf_counter()
            i = j = c_s = 0
            na, nb = len(a), len(b)
            while i < na and j < nb:
                if a[i] == b[j]: c_s += 1; i += 1; j += 1
                elif a[i] < b[j]: i += 1
                else: j += 1
            ms["SortedArr"].append((time.perf_counter() - t0) * 1000)
            assert c_s == exact

        md_mem, _, t_mem, sig_mem, det_mem = paired_t(mem["WAH"], mem["Roaring"])
        md_ms, _, t_ms, sig_ms, det_ms = paired_t(ms["WAH"], ms["Roaring"])
        results[reg] = {
            "bytes": {m: round(statistics.mean(mem[m]), 1) for m in mem},
            "intersect_ms": {m: round(statistics.mean(ms[m]), 4) for m in ms},
            "paired_t_wah_vs_roaring_bytes": {"mean_diff": round(md_mem, 1), "t_stat": round(t_mem, 3), "df": 11, "t_crit": T_CRIT_DF11, "significant": sig_mem, "deterministic": det_mem},
            "paired_t_wah_vs_roaring_ms": {"mean_diff": round(md_ms, 4), "t_stat": round(t_ms, 3), "df": 11, "t_crit": T_CRIT_DF11, "significant": sig_ms, "deterministic": det_ms},
        }

    wah_wins_clustered_mem = results["clustered_1pct"]["paired_t_wah_vs_roaring_bytes"]["mean_diff"] < 0 and results["clustered_1pct"]["paired_t_wah_vs_roaring_bytes"]["significant"]
    wah_wins_clustered_ms = results["clustered_1pct"]["paired_t_wah_vs_roaring_ms"]["mean_diff"] < 0 and results["clustered_1pct"]["paired_t_wah_vs_roaring_ms"]["significant"]
    wah_loses_sparse = results["uniform_sparse_1pct"]["paired_t_wah_vs_roaring_bytes"]["mean_diff"] > 0 and results["uniform_sparse_1pct"]["paired_t_wah_vs_roaring_bytes"]["significant"]

    if wah_wins_clustered_mem and wah_wins_clustered_ms and wah_loses_sparse:
        verdict = "有条件成立"
    elif wah_wins_clustered_mem:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P13 WAH Bitmap vs Roaring Bitmap vs Dense Bitset vs Sorted Array",
        "hypothesis": "WAH 在聚簇连片分布 (clustered_1pct) 上内存占用与交集耗时均显著优于 Roaring Bitmap，但在均匀稀疏分布 (uniform_sparse_1pct) 上因游程碎片化而劣于 Roaring。",
        "failure_criterion": "若 WAH 在 clustered_1pct 上未能同时在内存或耗时上优于 Roaring，则主假设不成立。",
        "verdict": verdict,
        "wah_wins_clustered_mem": wah_wins_clustered_mem,
        "wah_wins_clustered_ms": wah_wins_clustered_ms,
        "wah_loses_sparse": wah_loses_sparse,
        "methodology_note": "本实验 Roaring 基线为 RoaringLite (Array+Bitmap 双容器，未实现 Roaring+Run Container 游程容器)；且 UNIVERSE=2^18 (32KB) 处于 L1 缓存尺度，在更大稀疏全域 (如 2^32) 上 Dense Bitset 将不可行而 Roaring/WAH 优势更显著。",
        "regimes": results,
    }
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    x = [0, 1, 2]
    w = 0.2
    labels = ["Clustered 1%", "Uniform Sparse 1%", "Dense 40%"]
    for idx, (m, col) in enumerate([("WAH", "#8b5cf6"), ("Roaring", "#0ea5e9"), ("Dense", "#64748b"), ("SortedArr", "#f59e0b")]):
        vals = [results[r]["bytes"][m] / 1024.0 for r in regimes]
        axes[0].bar([i + (idx - 1.5) * w for i in x], vals, width=w, label=m, color=col)
    axes[0].set_xticks(x); axes[0].set_xticklabels(labels)
    axes[0].set_ylabel("Memory Footprint (KB)")
    axes[0].set_title("Compressed Set Memory (Universe = 262,144)")
    axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.3)

    for idx, (m, col) in enumerate([("WAH", "#8b5cf6"), ("Roaring", "#0ea5e9"), ("Dense", "#64748b"), ("SortedArr", "#f59e0b")]):
        vals = [results[r]["intersect_ms"][m] for r in regimes]
        axes[1].bar([i + (idx - 1.5) * w for i in x], vals, width=w, label=m, color=col)
    axes[1].set_xticks(x); axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("Intersection Time (ms)")
    axes[1].set_title("Set Intersection Latency (Exact Verified, 12 Seeds)")
    axes[1].set_yscale("log")
    axes[1].legend(fontsize=8); axes[1].grid(axis="y", alpha=0.3)

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P13 Compressed Bitmap Set-Ops Benchmark — Verdict: {verdict_en}", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(base_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict}, cl_mem={wah_wins_clustered_mem}, cl_ms={wah_wins_clustered_ms}, sp_lose={wah_loses_sparse}")


if __name__ == "__main__":
    run_experiment()
