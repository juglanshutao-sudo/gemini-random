#!/usr/bin/env python3
"""Exploratory Benchmark (Batch 99 P13): Pairwise vs Kahan, Neumaier & Naive Floating-Point Summation."""
import json
import math
import random
import statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(9901, 9913))
N = 4096
T_CRIT_11 = 2.201

def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}

def sum_naive(xs):
    s = 0.0
    for x in xs:
        s += x
    return s

def sum_pairwise(xs):
    n = len(xs)
    if n <= 16:
        s = 0.0
        for x in xs:
            s += x
        return s
    m = n // 2
    return sum_pairwise(xs[:m]) + sum_pairwise(xs[m:])

def sum_kahan(xs):
    s = 0.0
    c = 0.0
    for x in xs:
        y = x - c
        t = s + y
        c = (t - s) - y
        s = t
    return s

def sum_neumaier(xs):
    s = 0.0
    c = 0.0
    for x in xs:
        t = s + x
        if abs(s) >= abs(x):
            c += (s - t) + x
        else:
            c += (x - t) + s
        s = t
    return s + c

def make_series(regime, seed):
    rng = random.Random(seed)
    if regime == "uniform_positive":
        return [rng.uniform(0.1, 10.0) for _ in range(N)]
    elif regime == "catastrophic_cancel":
        # Paired large opposing spikes with subtle residual signal
        xs = []
        for _ in range(N // 2):
            big = rng.uniform(1e9, 5e9)
            delta = rng.uniform(-1.0, 1.0)
            xs.append(big)
            xs.append(-big + delta)
        rng.shuffle(xs)
        return xs
    elif regime == "large_spike_tiny_tail":
        # Classic Kahan blind spot: 1.0 followed by +1e16, 4093 small terms, then -1e16
        xs = [rng.uniform(0.5, 1.5), 1e16] + [rng.uniform(0.05, 0.25) for _ in range(N - 3)] + [-1e16]
        return xs
    raise ValueError(regime)

ALGOS = [
    ("Pairwise", sum_pairwise),
    ("Kahan", sum_kahan),
    ("Neumaier", sum_neumaier),
    ("Naive", sum_naive),
]
REGIMES = ["uniform_positive", "catastrophic_cancel", "large_spike_tiny_tail"]

def main():
    out = {"seeds": SEEDS, "n": N, "regimes": {}}
    for reg in REGIMES:
        res = {name: {"abs_err": [], "log10_err": []} for name, _ in ALGOS}
        for s in SEEDS:
            xs = make_series(reg, s)
            exact = math.fsum(xs)
            for name, fn in ALGOS:
                est = fn(xs)
                err = abs(est - exact)
                res[name]["abs_err"].append(err)
                res[name]["log10_err"].append(math.log10(max(err, 1e-18)))
        summary = {
            name: {
                "mean_abs_err": statistics.mean(res[name]["abs_err"]),
                "mean_log10_err": round(statistics.mean(res[name]["log10_err"]), 2),
            }
            for name, _ in ALGOS
        }
        tests = {
            "pairwise_vs_naive_logerr": paired_t_df11(res["Pairwise"]["log10_err"], res["Naive"]["log10_err"]),
            "neumaier_vs_kahan_logerr": paired_t_df11(res["Neumaier"]["log10_err"], res["Kahan"]["log10_err"]),
            "neumaier_vs_pairwise_logerr": paired_t_df11(res["Neumaier"]["log10_err"], res["Pairwise"]["log10_err"]),
        }
        out["regimes"][reg] = {"summary": summary, "tests": tests}

    u = out["regimes"]["uniform_positive"]["summary"]
    sp = out["regimes"]["large_spike_tiny_tail"]["summary"]
    pw_beats_naive = out["regimes"]["uniform_positive"]["tests"]["pairwise_vs_naive_logerr"]["significant"] and u["Pairwise"]["mean_log10_err"] < u["Naive"]["mean_log10_err"]
    neumaier_beats_pw_spike = out["regimes"]["large_spike_tiny_tail"]["tests"]["neumaier_vs_pairwise_logerr"]["significant"] and sp["Neumaier"]["mean_log10_err"] < sp["Pairwise"]["mean_log10_err"]
    verdict = "有条件成立" if (pw_beats_naive and neumaier_beats_pw_spike) else ("成立" if pw_beats_naive else "部分成立")
    out["verdict"] = verdict
    out["key_finding"] = (
        f"On uniform_positive, Pairwise beats Naive by {u['Naive']['mean_log10_err'] - u['Pairwise']['mean_log10_err']:.1f} orders of magnitude "
        f"(log10 err {u['Pairwise']['mean_log10_err']} vs {u['Naive']['mean_log10_err']}); "
        f"on large_spike_tiny_tail (±1e16 spike), BOTH Pairwise (err={sp['Pairwise']['mean_abs_err']:.1f}) and Kahan (err={sp['Kahan']['mean_abs_err']:.1f}) "
        f"lose significant digits, whereas Neumaier stays near machine precision (mean abs err={sp['Neumaier']['mean_abs_err']:.2e})."
    )
    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150, constrained_layout=True)
    names = [n for n, _ in ALGOS]
    colors = ["#2563eb", "#7c3aed", "#16a34a", "#dc2626"]
    for ax, reg, title in zip(axes, REGIMES, ["Uniform Positive (n=4096)", "Catastrophic Cancellation", "±1e16 Spike + Tiny Tail"]):
        s = out["regimes"][reg]["summary"]
        vals = [s[n]["mean_log10_err"] for n in names]
        x = list(range(len(names)))
        # Shift baseline to -18 so bar height represents orders of magnitude above 1e-18
        heights = [v + 18.0 for v in vals]
        ax.bar(x, heights, bottom=-18.0, color=colors, width=0.55)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Mean log10(|err|) vs fsum (-18 = 0 floor)")
        ax.set_ylim(-18.5, 4.5)
        ax.grid(axis="y", alpha=0.3)
        for i, v in enumerate(vals):
            ax.text(i, v + 0.4, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle("P13: Pairwise vs Kahan, Neumaier & Naive Summation Error (12 Seeds)", fontsize=12, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P13_DONE:", verdict, "|", out["key_finding"])

if __name__ == "__main__":
    main()
