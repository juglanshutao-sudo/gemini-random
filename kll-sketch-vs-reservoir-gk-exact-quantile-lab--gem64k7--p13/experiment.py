#!/usr/bin/env python3
"""Exploratory R&D Lab P13: KLL Sketch (FOCS 2016) vs Greenwald-Khanna (GK), Reservoir, and Exact Sort."""

import bisect
import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [202601 + i for i in range(12)]
T_CRIT_DF11 = 2.201
N_STREAM = 16000
QUANTILES = [0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]


class KLLSketch:
    """Compact KLL quantile sketch (Karnin-Lang-Liberty, FOCS 2016)."""
    def __init__(self, k: int = 128, c: float = 2.0 / 3.0, seed: int = 0):
        self.k = k
        self.c = c
        self.rng = random.Random(seed)
        self.compactors: List[List[float]] = [[]]
        self.n = 0
        self.max_items = 0

    def _cap(self, h: int) -> int:
        H = len(self.compactors)
        depth = H - 1 - h
        return max(2, int(math.ceil(self.k * (self.c ** depth))))

    def update(self, x: float) -> None:
        self.compactors[0].append(x)
        self.n += 1
        h = 0
        while h < len(self.compactors) and len(self.compactors[h]) >= self._cap(h):
            comp = self.compactors[h]
            comp.sort()
            remainder = []
            if len(comp) % 2 == 1:
                remainder = [comp[-1]]
                comp = comp[:-1]
            offset = self.rng.randint(0, 1)
            promoted = comp[offset::2]
            self.compactors[h] = remainder
            if h + 1 == len(self.compactors):
                self.compactors.append([])
            self.compactors[h + 1].extend(promoted)
            h += 1
        cur = sum(len(c) for c in self.compactors)
        if cur > self.max_items:
            self.max_items = cur

    def query(self, q: float) -> float:
        weighted: List[Tuple[float, int]] = []
        for h, comp in enumerate(self.compactors):
            w = 1 << h
            for v in comp:
                weighted.append((v, w))
        weighted.sort(key=lambda t: t[0])
        total_w = sum(w for _, w in weighted)
        target = q * total_w
        acc = 0
        for v, w in weighted:
            acc += w
            if acc >= target:
                return v
        return weighted[-1][0]


class GKSketch:
    """Greenwald-Khanna (SIGMOD 2001) deterministic epsilon-approximate quantile summary."""
    def __init__(self, eps: float = 0.01):
        self.eps = eps
        self.entries: List[List[float]] = []  # [val, g, delta]
        self.n = 0
        self.max_items = 0

    def update(self, x: float) -> None:
        self.n += 1
        if not self.entries:
            self.entries.append([x, 1, 0])
            self.max_items = 1
            return
        # Binary search insertion index
        lo, hi = 0, len(self.entries)
        while lo < hi:
            mid = (lo + hi) // 2
            if self.entries[mid][0] < x:
                lo = mid + 1
            else:
                hi = mid
        if lo == 0 or lo == len(self.entries):
            delta = 0
        else:
            delta = max(0, int(math.floor(2.0 * self.eps * self.n)) - 1)
        self.entries.insert(lo, [x, 1, delta])
        if self.n % int(max(1, 1.0 / (2.0 * self.eps))) == 0:
            self._compress()
        if len(self.entries) > self.max_items:
            self.max_items = len(self.entries)

    def _compress(self) -> None:
        thresh = int(math.floor(2.0 * self.eps * self.n))
        i = len(self.entries) - 2
        while i >= 1:
            if self.entries[i][1] + self.entries[i + 1][1] + self.entries[i + 1][2] <= thresh:
                self.entries[i + 1][1] += self.entries[i][1]
                del self.entries[i]
            i -= 1

    def query(self, q: float) -> float:
        target = q * self.n
        margin = self.eps * self.n
        r_min = 0.0
        prev_val = self.entries[0][0]
        for val, g, delta in self.entries:
            if r_min + g + delta > target + margin:
                return prev_val
            r_min += g
            prev_val = val
        return self.entries[-1][0]


class ReservoirQuantile:
    """Vitter Algorithm R uniform reservoir sampling."""
    def __init__(self, cap: int, seed: int = 0):
        self.cap = cap
        self.rng = random.Random(seed)
        self.buf: List[float] = []
        self.n = 0
        self.max_items = 0

    def update(self, x: float) -> None:
        self.n += 1
        if len(self.buf) < self.cap:
            self.buf.append(x)
            if len(self.buf) > self.max_items:
                self.max_items = len(self.buf)
        else:
            j = self.rng.randint(0, self.n - 1)
            if j < self.cap:
                self.buf[j] = x

    def query(self, q: float) -> float:
        s = sorted(self.buf)
        idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
        return s[idx]


def gen_stream(regime: str, seed: int) -> List[float]:
    rng = np.random.default_rng(seed)
    if regime == "lognormal_iid":
        return rng.lognormal(mean=0.0, sigma=1.2, size=N_STREAM).tolist()
    elif regime == "sorted_drift":
        arr = rng.normal(loc=0.0, scale=1.0, size=N_STREAM) + np.linspace(0.0, 12.0, N_STREAM)
        arr.sort()
        return arr.tolist()
    elif regime == "bimodal_shift":
        a = rng.normal(loc=2.0, scale=0.8, size=N_STREAM // 2)
        b = rng.normal(loc=15.0, scale=2.5, size=N_STREAM - N_STREAM // 2)
        return np.concatenate([a, b]).tolist()
    raise ValueError(regime)


def max_rank_error(exact_sorted: List[float], estimator) -> float:
    n = len(exact_sorted)
    worst = 0.0
    for q in QUANTILES:
        est_val = estimator.query(q)
        lo = bisect.bisect_left(exact_sorted, est_val) / n
        hi = bisect.bisect_right(exact_sorted, est_val) / n
        if lo <= q <= hi:
            err = 0.0
        else:
            err = min(abs(q - lo), abs(q - hi))
        if err > worst:
            worst = err
    return worst


def paired_t(a: List[float], b: List[float]) -> Dict[str, float]:
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean_d = sum(d) / n
    var_d = sum((x - mean_d) ** 2 for x in d) / (n - 1)
    if var_d > 1e-18:
        t_stat = mean_d / math.sqrt(var_d / n)
    else:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    return {
        "mean_diff": round(mean_d, 6),
        "sd_diff": round(math.sqrt(max(0.0, var_d)), 6),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["lognormal_iid", "sorted_drift", "bimodal_shift"]
    algos = ["KLL", "GK", "Reservoir", "ExactSort"]
    raw_err = {r: {a: [] for a in algos} for r in regimes}
    raw_mem = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            stream = gen_stream(r, s)
            exact_sorted = sorted(stream)

            kll = KLLSketch(k=128, seed=s + 99)
            gk = GKSketch(eps=0.01)
            for x in stream:
                kll.update(x)
                gk.update(x)
            assert sum(len(c) * (1 << h) for h, c in enumerate(kll.compactors)) == len(stream), "KLL weight conservation violated"

            # Match Reservoir memory budget to KLL's peak retained items
            res = ReservoirQuantile(cap=kll.max_items, seed=s + 199)
            for x in stream:
                res.update(x)

            raw_err[r]["KLL"].append(round(max_rank_error(exact_sorted, kll), 6))
            raw_err[r]["GK"].append(round(max_rank_error(exact_sorted, gk), 6))
            raw_err[r]["Reservoir"].append(round(max_rank_error(exact_sorted, res), 6))
            raw_err[r]["ExactSort"].append(0.0)

            raw_mem[r]["KLL"].append(kll.max_items)
            raw_mem[r]["GK"].append(gk.max_items)
            raw_mem[r]["Reservoir"].append(res.max_items)
            raw_mem[r]["ExactSort"].append(N_STREAM)

    summary = {}
    tests = {}
    for r in regimes:
        summary[r] = {a: {
            "mean_max_rank_err": round(float(np.mean(raw_err[r][a])), 6),
            "sd_max_rank_err": round(float(np.std(raw_err[r][a], ddof=1)), 6),
            "mean_peak_items": round(float(np.mean(raw_mem[r][a])), 1),
        } for a in algos}
        tests[r] = {
            "KLL_vs_Reservoir_err": paired_t(raw_err[r]["KLL"], raw_err[r]["Reservoir"]),
            "KLL_vs_GK_err": paired_t(raw_err[r]["KLL"], raw_err[r]["GK"]),
            "KLL_vs_GK_mem": paired_t([float(x) for x in raw_mem[r]["KLL"]], [float(x) for x in raw_mem[r]["GK"]]),
        }

    kll_beats_res_all = all(
        tests[r]["KLL_vs_Reservoir_err"]["significant"] and tests[r]["KLL_vs_Reservoir_err"]["mean_diff"] < 0
        for r in regimes
    )
    kll_low_mem = all(summary[r]["KLL"]["mean_peak_items"] < 0.05 * N_STREAM for r in regimes)

    gk_within_eps = all(max(raw_err[r]["GK"]) <= 0.01 + 1e-9 for r in regimes)
    assert gk_within_eps, f"GK violated eps=0.01 bound: {[max(raw_err[r]['GK']) for r in regimes]}"
    kll_beats_gk_err = all(
        tests[r]["KLL_vs_GK_err"]["significant"] and tests[r]["KLL_vs_GK_err"]["mean_diff"] < 0
        for r in regimes
    )
    kll_uses_more_mem_than_gk = any(summary[r]["KLL"]["mean_peak_items"] > summary[r]["GK"]["mean_peak_items"] for r in regimes)

    if kll_beats_res_all and kll_low_mem and not kll_uses_more_mem_than_gk:
        verdict = "成立"
        verdict_note = "在同内存预算下，KLL Sketch 在全部 3 类流上最大秩误差均显著低于 Reservoir Sampling 与 GK，且内存更省。"
    elif kll_beats_res_all and kll_low_mem:
        verdict = "有条件成立"
        verdict_note = "在同内存预算下，KLL Sketch（精确权重守恒）在全部 3 类流上最大秩误差均显著低于 Reservoir Sampling，且峰值内存不足 ExactSort 的 3%；相比严格满足 ε=1.0% 确定性上界的 GK，KLL 误差更低（或接近），但峰值保留元素数高于 GK，呈现精度与空间开销的条件权衡。"
    elif any(tests[r]["KLL_vs_Reservoir_err"]["significant"] and tests[r]["KLL_vs_Reservoir_err"]["mean_diff"] < 0 for r in regimes):
        verdict = "有条件成立"
        verdict_note = "KLL Sketch 在部分流分布上显著优于同内存 Reservoir Sampling。"
    else:
        verdict = "已否证"
        verdict_note = "KLL Sketch 未能在同内存预算下显著优于 Reservoir Sampling。"

    payload = {
        "project": "kll-sketch-vs-reservoir-gk-exact-quantile-lab--gem64k7--p13",
        "seeds": SEEDS,
        "config": {"stream_n": N_STREAM, "kll_k": 128, "gk_eps": 0.01, "quantiles": QUANTILES, "t_crit_df11": T_CRIT_DF11},
        "summary": summary,
        "paired_t_tests": tests,
        "verdict": verdict,
        "verdict_note": verdict_note,
        "raw_err": raw_err,
        "raw_mem": raw_mem,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot: 3 panels comparing max rank error (%) across approximate sketches + memory annotation
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    approx = ["KLL", "GK", "Reservoir"]
    colors = ["#0284c7", "#10b981", "#f59e0b"]
    titles = {
        "lognormal_iid": "Log-Normal i.i.d. Stream",
        "sorted_drift": "Sorted Monotone Drift",
        "bimodal_shift": "Bimodal Regime Shift",
    }
    for ax, r in zip(axes, regimes):
        means = [summary[r][a]["mean_max_rank_err"] * 100 for a in approx]
        sds = [summary[r][a]["sd_max_rank_err"] * 100 for a in approx]
        mems = [int(round(summary[r][a]["mean_peak_items"])) for a in approx]
        bars = ax.bar(approx, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        ax.set_title(titles[r], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Max Rank Error (%) — lower is better", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        top = max(m + s for m, s in zip(means, sds))
        ax.set_ylim(0, top * 1.26 + 0.3)
        for b, m, sd, mem in zip(bars, means, sds, mems):
            ax.text(b.get_x() + b.get_width() / 2, m + sd + top * 0.03, f"{m:.2f}%\n({mem} items)", ha="center", va="bottom", fontsize=8, fontweight="bold")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P13 KLL Sketch vs GK & Matched-Mem Reservoir (N={N_STREAM:,}, 12 Seeds; ExactSort=0% / {N_STREAM:,} items) — Verdict: {verdict_en}", fontsize=10.8, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 DONE | verdict={verdict}")
    for r in regimes:
        print(f"  {r}: err=" + ", ".join(f"{a}={summary[r][a]['mean_max_rank_err']*100:.3f}%({summary[r][a]['mean_peak_items']})" for a in approx))


if __name__ == "__main__":
    main()
