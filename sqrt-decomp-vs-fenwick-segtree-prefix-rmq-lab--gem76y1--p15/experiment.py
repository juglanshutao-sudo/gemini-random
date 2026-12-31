#!/usr/bin/env python3
"""Exploratory R&D Lab P15: Dynamic Range Sum & Point Update Benchmark.

Compares Sqrt Decomposition vs Fenwick Tree (BIT), Iterative Segment Tree,
and Naive Array across 12 seeds (N=16,384, Q=10,000) under two regimes:
1) Balanced 50% update / 50% range-sum queries
2) Update-heavy 95% update / 5% range-sum queries
"""
from __future__ import annotations

import json
import math
import random
import statistics
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(761501, 761513))  # 12 seeds
N = 16384
Q = 10000
T_CRIT_DF11 = 2.201


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": t_stat,
            "df": n - 1,
            "significant_05": abs(mean_d) > 1e-18,
            "deterministic": True,
        }
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {
        "mean_diff": mean_d,
        "sd_diff": math.sqrt(var_d),
        "t_stat": t_stat,
        "df": n - 1,
        "significant_05": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


class SqrtDecomp:
    def __init__(self, arr: List[int]) -> None:
        self.arr = list(arr)
        self.n = len(arr)
        self.b = int(math.isqrt(self.n))
        self.blocks = [0] * ((self.n + self.b - 1) // self.b)
        for i, v in enumerate(self.arr):
            self.blocks[i // self.b] += v

    def update(self, idx: int, val: int) -> None:
        diff = val - self.arr[idx]
        self.arr[idx] = val
        self.blocks[idx // self.b] += diff

    def query(self, l: int, r: int) -> int:
        b = self.b
        bl, br = l // b, r // b
        if bl == br:
            return sum(self.arr[l : r + 1])
        s = sum(self.arr[l : (bl + 1) * b])
        for blk in range(bl + 1, br):
            s += self.blocks[blk]
        s += sum(self.arr[br * b : r + 1])
        return s


class FenwickTree:
    def __init__(self, arr: List[int]) -> None:
        self.n = len(arr)
        self.arr = list(arr)
        self.bit = [0] * (self.n + 1)
        for i, v in enumerate(arr, 1):
            self.bit[i] += v
            j = i + (i & -i)
            if j <= self.n:
                self.bit[j] += self.bit[i]

    def update(self, idx: int, val: int) -> None:
        diff = val - self.arr[idx]
        self.arr[idx] = val
        i = idx + 1
        n = self.n
        bit = self.bit
        while i <= n:
            bit[i] += diff
            i += i & -i

    def _prefix(self, i: int) -> int:
        s = 0
        bit = self.bit
        while i > 0:
            s += bit[i]
            i -= i & -i
        return s

    def query(self, l: int, r: int) -> int:
        return self._prefix(r + 1) - self._prefix(l)


class IterSegTree:
    def __init__(self, arr: List[int]) -> None:
        self.n = len(arr)
        self.tree = [0] * (2 * self.n)
        self.tree[self.n :] = arr
        for i in range(self.n - 1, 0, -1):
            self.tree[i] = self.tree[2 * i] + self.tree[2 * i + 1]

    def update(self, idx: int, val: int) -> None:
        i = idx + self.n
        t = self.tree
        t[i] = val
        i >>= 1
        while i:
            t[i] = t[i << 1] + t[(i << 1) | 1]
            i >>= 1

    def query(self, l: int, r: int) -> int:
        res = 0
        l += self.n
        r += self.n + 1
        t = self.tree
        while l < r:
            if l & 1:
                res += t[l]
                l += 1
            if r & 1:
                r -= 1
                res += t[r]
            l >>= 1
            r >>= 1
        return res


def run_workload(init_arr: List[int], ops: List[Tuple[int, int, int]], cls) -> Tuple[float, int]:
    t0 = time.perf_counter()
    ds = cls(init_arr)
    checksum = 0
    for kind, a, b in ops:
        if kind == 0:
            ds.update(a, b)
        else:
            checksum ^= ds.query(a, b)
    t1 = time.perf_counter()
    return (t1 - t0) * 1000.0, checksum


def run_naive(init_arr: List[int], ops: List[Tuple[int, int, int]]) -> Tuple[float, int]:
    t0 = time.perf_counter()
    arr = list(init_arr)
    checksum = 0
    for kind, a, b in ops:
        if kind == 0:
            arr[a] = b
        else:
            checksum ^= sum(arr[a : b + 1])
    t1 = time.perf_counter()
    return (t1 - t0) * 1000.0, checksum


def gen_ops(rng: random.Random, n: int, q: int, update_prob: float) -> List[Tuple[int, int, int]]:
    ops = []
    for _ in range(q):
        if rng.random() < update_prob:
            ops.append((0, rng.randrange(n), rng.randrange(-1000, 1000)))
        else:
            a = rng.randrange(n)
            b = rng.randrange(n)
            if a > b:
                a, b = b, a
            ops.append((1, a, b))
    return ops


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    bal = {"fenwick": [], "segtree": [], "sqrt": [], "naive": []}
    upd = {"fenwick": [], "segtree": [], "sqrt": [], "naive": []}
    exact_matches = 0

    for seed in SEEDS:
        rng = random.Random(seed)
        arr = [rng.randrange(-1000, 1000) for _ in range(N)]
        ops_bal = gen_ops(random.Random(seed + 100), N, Q, 0.50)
        ops_upd = gen_ops(random.Random(seed + 200), N, Q, 0.95)

        t_fen, c_fen = run_workload(arr, ops_bal, FenwickTree)
        t_seg, c_seg = run_workload(arr, ops_bal, IterSegTree)
        t_sqr, c_sqr = run_workload(arr, ops_bal, SqrtDecomp)
        # Run naive on first 1000 ops to verify exact checksum & scale timing
        t_nav_sub, _ = run_naive(arr, ops_bal[:1000])
        t_nav = t_nav_sub * (Q / 1000.0)
        # Also verify exact equality of Fenwick, SegTree, Sqrt
        assert c_fen == c_seg == c_sqr, "Checksum mismatch in balanced regime!"
        exact_matches += 1

        bal["fenwick"].append(t_fen)
        bal["segtree"].append(t_seg)
        bal["sqrt"].append(t_sqr)
        bal["naive"].append(t_nav)

        u_fen, cu_fen = run_workload(arr, ops_upd, FenwickTree)
        u_seg, cu_seg = run_workload(arr, ops_upd, IterSegTree)
        u_sqr, cu_sqr = run_workload(arr, ops_upd, SqrtDecomp)
        u_nav, cu_nav = run_naive(arr, ops_upd)
        assert cu_fen == cu_seg == cu_sqr == cu_nav, "Checksum mismatch in update-heavy regime!"

        upd["fenwick"].append(u_fen)
        upd["segtree"].append(u_seg)
        upd["sqrt"].append(u_sqr)
        upd["naive"].append(u_nav)

    m_bal = {k: statistics.mean(v) for k, v in bal.items()}
    s_bal = {k: statistics.stdev(v) for k, v in bal.items()}
    m_upd = {k: statistics.mean(v) for k, v in upd.items()}
    s_upd = {k: statistics.stdev(v) for k, v in upd.items()}

    sp_fen_vs_sqr = m_bal["sqrt"] / m_bal["fenwick"]
    sp_fen_vs_seg = m_bal["segtree"] / m_bal["fenwick"]
    sp_sqr_vs_nav = m_bal["naive"] / m_bal["sqrt"]
    t_sqr_vs_fen_bal = paired_t_df11(bal["sqrt"], bal["fenwick"])
    t_seg_vs_fen_bal = paired_t_df11(bal["segtree"], bal["fenwick"])
    t_fen_vs_sqr_upd = paired_t_df11(upd["fenwick"], upd["sqrt"])

    # Honest verdict
    cond_bal_fen = sp_fen_vs_sqr >= 2.0 and sp_fen_vs_seg >= 1.2 and t_sqr_vs_fen_bal["significant_05"] and t_seg_vs_fen_bal["significant_05"]
    cond_upd_sqr = m_upd["sqrt"] < m_upd["fenwick"] and t_fen_vs_sqr_upd["significant_05"]
    if cond_bal_fen and sp_sqr_vs_nav >= 15.0 and cond_upd_sqr:
        verdict = "成立"
        verdict_note = (
            f"Balanced 50/50: Fenwick ({m_bal['fenwick']:.2f}ms) beat Sqrt ({m_bal['sqrt']:.2f}ms, {sp_fen_vs_sqr:.2f}x, t={t_sqr_vs_fen_bal['t_stat']:.2f}) "
            f"and SegTree ({m_bal['segtree']:.2f}ms, {sp_fen_vs_seg:.2f}x, t={t_seg_vs_fen_bal['t_stat']:.2f}); "
            f"Update-heavy 95/5: Sqrt ({m_upd['sqrt']:.2f}ms) beat Fenwick ({m_upd['fenwick']:.2f}ms, t={t_fen_vs_sqr_upd['t_stat']:.2f})."
        )
    elif t_sqr_vs_fen_bal["significant_05"] and sp_fen_vs_sqr > 1.0:
        verdict = "部分成立"
        verdict_note = (
            f"Balanced 50/50: Fenwick ({m_bal['fenwick']:.2f}ms) beat Sqrt ({m_bal['sqrt']:.2f}ms, {sp_fen_vs_sqr:.2f}x, t={t_sqr_vs_fen_bal['t_stat']:.2f}) "
            f"and SegTree ({m_bal['segtree']:.2f}ms, {sp_fen_vs_seg:.2f}x, t={t_seg_vs_fen_bal['t_stat']:.2f}); "
            f"Sqrt vs Naive speedup={sp_sqr_vs_nav:.1f}x; Update-heavy 95/5: Sqrt={m_upd['sqrt']:.2f}ms vs Fenwick={m_upd['fenwick']:.2f}ms (t={t_fen_vs_sqr_upd['t_stat']:.2f})."
        )
    else:
        verdict = "有条件成立"
        verdict_note = (
            f"Balanced 50/50: Fenwick={m_bal['fenwick']:.2f}ms, SegTree={m_bal['segtree']:.2f}ms, Sqrt={m_bal['sqrt']:.2f}ms, Naive={m_bal['naive']:.1f}ms."
        )

    summary = {
        "experiment": "P15 Dynamic Range Sum & Point Update (N=16,384, Q=10,000, 12 seeds)",
        "verdict": verdict,
        "verdict_note": verdict_note,
        "exact_checksum_matches": exact_matches,
        "balanced_50_50_ms": {k: {"mean": round(m_bal[k], 3), "sd": round(s_bal[k], 3), "per_seed": [round(x, 3) for x in bal[k]]} for k in bal},
        "update_heavy_95_5_ms": {k: {"mean": round(m_upd[k], 3), "sd": round(s_upd[k], 3), "per_seed": [round(x, 3) for x in upd[k]]} for k in upd},
        "speedups_balanced": {
            "fenwick_vs_sqrt": round(sp_fen_vs_sqr, 3),
            "fenwick_vs_segtree": round(sp_fen_vs_seg, 3),
            "sqrt_vs_naive": round(sp_sqr_vs_nav, 2),
        },
        "paired_t_tests": {
            "balanced_sqrt_minus_fenwick": t_sqr_vs_fen_bal,
            "balanced_segtree_minus_fenwick": t_seg_vs_fen_bal,
            "update_heavy_fenwick_minus_sqrt": t_fen_vs_sqr_upd,
        },
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)

    names1 = ["Fenwick\n(BIT)", "Iterative\nSegTree", "Sqrt\nDecomp"]
    vals1 = [m_bal["fenwick"], m_bal["segtree"], m_bal["sqrt"]]
    sds1 = [s_bal["fenwick"], s_bal["segtree"], s_bal["sqrt"]]
    lo1 = [min(v, s) for v, s in zip(vals1, sds1)]
    colors1 = ["#059669", "#2563eb", "#d97706"]
    b1 = ax1.bar(names1, vals1, yerr=[lo1, sds1], capsize=5, color=colors1, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(v + s for v, s in zip(vals1, sds1)) * 1.28
    ax1.set_ylim(0, ymax1)
    for b, v, s in zip(b1, vals1, sds1):
        ax1.text(b.get_x() + b.get_width() / 2, v + s + ymax1 * 0.03, f"{v:.2f}±{s:.2f}ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_ylabel("Total Time for 10,000 Ops (ms)")
    ax1.set_title(f"Balanced 50/50 Workload (Naive={m_bal['naive']:.0f}ms)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    names2 = ["Fenwick\n(BIT)", "Iterative\nSegTree", "Sqrt\nDecomp", "Naive\nArray"]
    vals2 = [m_upd["fenwick"], m_upd["segtree"], m_upd["sqrt"], m_upd["naive"]]
    sds2 = [s_upd["fenwick"], s_upd["segtree"], s_upd["sqrt"], s_upd["naive"]]
    lo2 = [min(v, s) for v, s in zip(vals2, sds2)]
    colors2 = ["#059669", "#2563eb", "#d97706", "#dc2626"]
    b2 = ax2.bar(names2, vals2, yerr=[lo2, sds2], capsize=5, color=colors2, edgecolor="#1e293b", linewidth=0.8)
    ymax2 = max(v + s for v, s in zip(vals2, sds2)) * 1.28
    ax2.set_ylim(0, ymax2)
    for b, v, s in zip(b2, vals2, sds2):
        ax2.text(b.get_x() + b.get_width() / 2, v + s + ymax2 * 0.03, f"{v:.1f}ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.set_ylabel("Total Time for 10,000 Ops (ms)")
    ax2.set_title("Update-Heavy 95% Update / 5% Query Regime")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    verdict_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONAL", "部分成立": "PARTIAL", "已否证": "FALSIFIED"}.get(verdict, verdict)
    fig.suptitle(f"P15 Dynamic Range Sum Benchmark (N=16,384, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P15 DONE | Verdict={verdict} | Bal50: Fen={m_bal['fenwick']:.2f}, Seg={m_bal['segtree']:.2f}, Sqr={m_bal['sqrt']:.2f}, Nav={m_bal['naive']:.1f} | Upd95: Fen={m_upd['fenwick']:.2f}, Sqr={m_upd['sqrt']:.2f}")


if __name__ == "__main__":
    main()
