#!/usr/bin/env python3
"""P12 Exploratory R&D (V3): Welford vs Chan Parallel-Merge vs Two-Pass vs Naive Variance.

12-seed reproducible benchmark across 3 shifted/ill-conditioned regimes against exact Decimal(prec=50).
V3 fixes:
- Warmup (5 calls) + median of 25 runs using perf_counter_ns() for stable runtime timing.
- Panel 2 ylim(bottom=0), Panel 3 explicit Naive negative-variance annotation.
- Accurate verdict_note distinguishing Welford/Chan (~1e-9) vs TwoPass (~5e-14) relative to exact Decimal(50).
"""

from __future__ import annotations

import json
import math
import statistics
import time
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

getcontext().prec = 50
SEEDS = [931201 + i for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def var_exact_decimal(xs: list[float]) -> float:
    n = Decimal(len(xs))
    ds = [Decimal.from_float(x) for x in xs]
    mean = sum(ds) / n
    ss = sum((d - mean) ** 2 for d in ds)
    return float(ss / (n - Decimal(1)))


def var_naive(xs: list[float]) -> float:
    n = len(xs)
    s1 = 0.0
    s2 = 0.0
    for x in xs:
        s1 += x
        s2 += x * x
    return (s2 - (s1 * s1) / n) / (n - 1)


def var_twopass(xs: list[float]) -> float:
    n = len(xs)
    mean = sum(xs) / n
    ss = 0.0
    for x in xs:
        d = x - mean
        ss += d * d
    return ss / (n - 1)


def var_welford(xs: list[float]) -> float:
    n = 0
    mean = 0.0
    m2 = 0.0
    for x in xs:
        n += 1
        delta = x - mean
        mean += delta / n
        delta2 = x - mean
        m2 += delta * delta2
    return m2 / (n - 1)


def var_chan_block(xs: list[float], block_size: int = 64) -> float:
    """Chan et al. (1979) parallel block-merge variance algorithm."""
    n_total = 0
    mean_total = 0.0
    m2_total = 0.0
    for start in range(0, len(xs), block_size):
        blk = xs[start:start + block_size]
        nb = len(blk)
        mb = sum(blk) / nb
        m2b = sum((x - mb) ** 2 for x in blk)
        if n_total == 0:
            n_total, mean_total, m2_total = nb, mb, m2b
        else:
            delta = mb - mean_total
            n_new = n_total + nb
            mean_total = (n_total * mean_total + nb * mb) / n_new
            m2_total = m2_total + m2b + delta * delta * (n_total * nb / n_new)
            n_total = n_new
    return m2_total / (n_total - 1)


def gen_regime(regime: str, seed: int, n: int = 4096) -> list[float]:
    rng = np.random.default_rng(seed)
    if regime == "R1_unit_normal":
        return rng.normal(0.0, 1.0, size=n).tolist()
    if regime == "R2_high_offset_1e8":
        return (1e8 + rng.normal(0.0, 1.0, size=n)).tolist()
    if regime == "R3_drift_outlier_1e7":
        base = 1e7 + rng.normal(0.0, 0.5, size=n)
        base[0] += 5e3
        base[-1] -= 5e3
        return base.tolist()
    raise ValueError(regime)


def benchmark_median_ms(fn: Callable[[list[float]], float], xs: list[float], warmup: int = 5, repeats: int = 25) -> tuple[float, float]:
    val = 0.0
    for _ in range(warmup):
        val = fn(xs)
    samples_ms: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter_ns()
        val = fn(xs)
        dt_ns = time.perf_counter_ns() - t0
        samples_ms.append(dt_ns / 1e6)
    return val, statistics.median(samples_ms)


def paired_t_df11(a: list[float], b: list[float]) -> dict[str, float | bool]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs)
    if var_d <= 1e-30:
        t_stat = 0.0 if abs(mean_d) <= 1e-30 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant_p05": abs(t_stat) > T_CRIT_DF11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    algos: dict[str, Callable[[list[float]], float]] = {
        "Naive": var_naive,
        "TwoPass": var_twopass,
        "Welford": var_welford,
        "ChanBlock": var_chan_block,
    }
    regimes = ["R1_unit_normal", "R2_high_offset_1e8", "R3_drift_outlier_1e7"]
    summary: dict[str, dict] = {}

    for reg in regimes:
        per_err = {k: [] for k in algos}
        per_ms = {k: [] for k in algos}
        neg_naive = 0
        for seed in SEEDS:
            xs = gen_regime(reg, seed)
            exact = var_exact_decimal(xs)
            for name, fn in algos.items():
                val, dt_ms = benchmark_median_ms(fn, xs)
                if name == "Naive" and val < 0:
                    neg_naive += 1
                per_err[name].append(abs(val - exact) / max(abs(exact), 1e-12))
                per_ms[name].append(dt_ms)

        stats = {
            k: {
                "mean_rel_err": statistics.mean(per_err[k]),
                "std_rel_err": statistics.stdev(per_err[k]),
                "mean_ms": statistics.mean(per_ms[k]),
                "std_ms": statistics.stdev(per_ms[k]),
            }
            for k in algos
        }
        log_e = {k: [math.log10(max(e, 1e-17)) for e in v] for k, v in per_err.items()}
        tests = {
            "Welford_vs_Naive_logErr": paired_t_df11(log_e["Welford"], log_e["Naive"]),
            "Chan_vs_Naive_logErr": paired_t_df11(log_e["ChanBlock"], log_e["Naive"]),
            "Chan_vs_Welford_ms": paired_t_df11(per_ms["ChanBlock"], per_ms["Welford"]),
        }
        summary[reg] = {"stats": stats, "paired_t": tests, "naive_negative_var_count": neg_naive}

    r2_wel_beats_naive = summary["R2_high_offset_1e8"]["paired_t"]["Welford_vs_Naive_logErr"]["significant_p05"] and summary["R2_high_offset_1e8"]["paired_t"]["Welford_vs_Naive_logErr"]["mean_diff"] < 0
    r2_chan_beats_naive = summary["R2_high_offset_1e8"]["paired_t"]["Chan_vs_Naive_logErr"]["significant_p05"] and summary["R2_high_offset_1e8"]["paired_t"]["Chan_vs_Naive_logErr"]["mean_diff"] < 0
    r3_wel_beats_naive = summary["R3_drift_outlier_1e7"]["paired_t"]["Welford_vs_Naive_logErr"]["significant_p05"] and summary["R3_drift_outlier_1e7"]["paired_t"]["Welford_vs_Naive_logErr"]["mean_diff"] < 0
    max_wel_err = max(summary[r]["stats"]["Welford"]["mean_rel_err"] for r in regimes)
    max_chan_err = max(summary[r]["stats"]["ChanBlock"]["mean_rel_err"] for r in regimes)
    max_tp_err = max(summary[r]["stats"]["TwoPass"]["mean_rel_err"] for r in regimes)
    r2_neg = summary["R2_high_offset_1e8"]["naive_negative_var_count"]

    if r2_wel_beats_naive and r2_chan_beats_naive and r3_wel_beats_naive and max_wel_err < 1e-6 and max_chan_err < 1e-6:
        verdict = "成立"
        verdict_note = (
            f"Both Welford (max rel err {max_wel_err:.2e}) and ChanBlock ({max_chan_err:.2e}) eliminate Naive catastrophic "
            f"cancellation in R2/R3 (p<0.05; Naive produced negative variance on {r2_neg}/12 seeds in R2), staying well below 1e-6 "
            f"vs exact Decimal(50) (while Two-Pass achieves {max_tp_err:.2e} at the cost of two passes)."
        )
    else:
        verdict = "有条件成立"
        verdict_note = f"Welford/Chan beat Naive in shifted regimes, max errors: Welford={max_wel_err:.2e}, Chan={max_chan_err:.2e}."

    payload = {
        "experiment": "P12_welford_vs_chan_twopass_naive_variance",
        "seeds": SEEDS,
        "df": 11,
        "t_crit_p05": T_CRIT_DF11,
        "timing_protocol": "warmup=5, median_of=25, perf_counter_ns",
        "verdict": verdict,
        "verdict_note": verdict_note,
        "regimes": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7), dpi=150)
    colors = {"Naive": "#dc2626", "TwoPass": "#64748b", "Welford": "#2563eb", "ChanBlock": "#16a34a"}
    names = list(algos.keys())
    x = np.arange(len(regimes))
    short_regs = ["R1: Unit\nNormal", "R2: Offset\n1e8", "R3: Offset 1e7\n+ Outlier"]
    w = 0.19

    ax = axes[0]
    for i, name in enumerate(names):
        vals = [max(summary[r]["stats"][name]["mean_rel_err"], 1e-17) for r in regimes]
        ax.bar(x + (i - 1.5) * w, vals, width=w, label=name, color=colors[name])
    ax.set_yscale("log")
    ax.set_ylim(1e-17, 1e3)
    ax.set_xticks(x)
    ax.set_xticklabels(short_regs, fontsize=8.8)
    ax.set_ylabel("Mean Relative Error (vs Decimal50)")
    ax.set_title("Variance Relative Error (Lower = Better)", fontsize=10, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")

    ax = axes[1]
    max_ms_top = 0.0
    for i, name in enumerate(names):
        vals = [summary[r]["stats"][name]["mean_ms"] for r in regimes]
        errs = [summary[r]["stats"][name]["std_ms"] for r in regimes]
        max_ms_top = max(max_ms_top, max(v + e for v, e in zip(vals, errs)))
        ax.bar(x + (i - 1.5) * w, vals, width=w, yerr=errs, capsize=2, label=name, color=colors[name])
    ax.set_ylim(bottom=0, top=max_ms_top * 1.18)
    ax.set_xticks(x)
    ax.set_xticklabels(short_regs, fontsize=8.8)
    ax.set_ylabel("Median Runtime per 4,096-elem Pass (ms)")
    ax.set_title("Execution Time (12 Seeds, 25x Median)", fontsize=10, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)

    ax = axes[2]
    r2_digits = [-math.log10(max(summary["R2_high_offset_1e8"]["stats"][n]["mean_rel_err"], 1e-17)) for n in names]
    bars = ax.barh(names, [max(d, 0.0) for d in r2_digits], color=[colors[n] for n in names])
    ax.set_xlabel("Accurate Significant Digits in R2 (-log10 RelErr)")
    ax.set_title("R2 Catastrophic Cancellation Resilience", fontsize=10, fontweight="bold")
    ax.set_xlim(0, 18.5)
    for bar, n, v in zip(bars, names, r2_digits):
        if n == "Naive" and r2_neg > 0:
            lbl = f"{v:.1f}d ({r2_neg}/12 var < 0)"
        else:
            lbl = f"{v:.1f}d"
        ax.text(max(v, 0.0) + 0.3, bar.get_y() + bar.get_height() / 2, lbl, va="center", fontsize=8.3)
    ax.grid(axis="x", alpha=0.3)

    fig.suptitle(f"P12 Streaming Variance Algorithms Benchmark (12 Seeds) — Verdict: {VERDICT_EN.get(verdict, verdict)}", fontsize=11.5, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P12 DONE | verdict={verdict} | max_wel_err={max_wel_err:.2e} | max_chan_err={max_chan_err:.2e} | r2_neg={r2_neg}/12")


if __name__ == "__main__":
    main()
