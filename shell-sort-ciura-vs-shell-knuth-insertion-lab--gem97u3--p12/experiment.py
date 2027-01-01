#!/usr/bin/env python3
"""Exploratory R&D (P12): Shell Sort Ciura Gaps vs Original Shell, Knuth & Insertion Sort Lab."""
import json, math, random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [9721 + i for i in range(12)]
T_CRIT_DF11 = 2.201

def shell_sort_count(arr, gaps):
    a = list(arr)
    n = len(a)
    comps = 0
    for g in gaps:
        if g >= n:
            continue
        for i in range(g, n):
            temp = a[i]
            j = i
            while j >= g:
                comps += 1
                if a[j - g] > temp:
                    a[j] = a[j - g]
                    j -= g
                else:
                    break
            a[j] = temp
    return a, comps

def gaps_ciura(n):
    base = [1, 4, 10, 23, 57, 132, 301, 701, 1750]
    while base[-1] < n:
        base.append(int(round(base[-1] * 2.25)))
    return [g for g in reversed(base) if g < n]

def gaps_knuth(n):
    gs = []
    h = 1
    while h < n:
        gs.append(h)
        h = 3 * h + 1
    return list(reversed(gs))

def gaps_original(n):
    gs = []
    h = n // 2
    while h >= 1:
        gs.append(h)
        h //= 2
    return gs

def insertion_sort_count(arr):
    return shell_sort_count(arr, [1])

def gen_array(regime, seed, n=1024):
    rng = random.Random(seed)
    if regime == "R1_UniformRandom":
        return [rng.randint(0, 100000) for _ in range(n)]
    elif regime == "R2_OddEvenAdversarial":
        # Classic Shell-Original O(n^2) adversarial permutation: evens get upper half, odds get lower half
        arr = [0] * n
        for i in range(n):
            arr[i] = (n // 2 + i // 2) if (i % 2 == 0) else (i // 2)
        # Small random perturbation across seeds (1% swaps)
        for _ in range(n // 100):
            u, v = rng.randrange(n), rng.randrange(n)
            arr[u], arr[v] = arr[v], arr[u]
        return arr
    elif regime == "R3_NearlySorted":
        arr = list(range(n))
        for _ in range(n // 40):
            idx = rng.randrange(n - 1)
            arr[idx], arr[idx + 1] = arr[idx + 1], arr[idx]
        return arr
    raise ValueError(regime)

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = math.inf if mean_d > 0 else (-math.inf if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return mean_d, t_stat

def main():
    n = 1024
    algos = {
        "Ciura": lambda a: shell_sort_count(a, gaps_ciura(len(a))),
        "Knuth": lambda a: shell_sort_count(a, gaps_knuth(len(a))),
        "Shell-Orig": lambda a: shell_sort_count(a, gaps_original(len(a))),
        "Insertion": insertion_sort_count,
    }
    regimes = ["R1_UniformRandom", "R2_OddEvenAdversarial", "R3_NearlySorted"]
    raw = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            arr = gen_array(r, s, n=n)
            exp = sorted(arr)
            for a, fn in algos.items():
                out_a, comps = fn(arr)
                assert out_a == exp, f"Sort mismatch for {a} on {r}"
                raw[r][a].append(comps)

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {a: {"mean": float(np.mean(raw[r][a])), "std": float(np.std(raw[r][a], ddof=1))} for a in algos}
        ttests[r] = {}
        # Lower comparisons is better -> test (base - Ciura) > 0
        for base in ("Knuth", "Shell-Orig", "Insertion"):
            md, ts = paired_t(raw[r][base], raw[r]["Ciura"])
            ttests[r][f"Ciura_saves_vs_{base}"] = {
                "mean_saved": md,
                "t_stat": (999.0 if math.isinf(ts) and ts > 0 else (-999.0 if math.isinf(ts) else ts)),
                "deterministic": bool(math.isinf(ts)),
                "sig_better": bool(ts > T_CRIT_DF11),
                "sig_worse": bool(ts < -T_CRIT_DF11),
            }

    c_r1_k = ttests["R1_UniformRandom"]["Ciura_saves_vs_Knuth"]["sig_better"]
    c_r1_o = ttests["R1_UniformRandom"]["Ciura_saves_vs_Shell-Orig"]["sig_better"]
    c_r2_o = ttests["R2_OddEvenAdversarial"]["Ciura_saves_vs_Shell-Orig"]["sig_better"]
    c_r2_k = ttests["R2_OddEvenAdversarial"]["Ciura_saves_vs_Knuth"]["sig_better"]
    c_r3_k = ttests["R3_NearlySorted"]["Ciura_saves_vs_Knuth"]["sig_better"]
    c_r3_ins = ttests["R3_NearlySorted"]["Ciura_saves_vs_Insertion"]["sig_better"]

    if c_r1_k and c_r1_o and c_r2_o and c_r3_ins:
        verdict = "成立"
    elif c_r1_k and c_r1_o and c_r2_o and not c_r3_ins:
        verdict = "有条件成立"
    elif c_r1_o or c_r2_o:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "shell-sort-ciura-vs-shell-knuth-insertion-lab--gem97u3--p12",
        "seeds": SEEDS,
        "array_size": n,
        "verdict": verdict,
        "checks": {
            "R1_Ciura_lt_Knuth": c_r1_k,
            "R1_Ciura_lt_ShellOrig": c_r1_o,
            "R2_Ciura_lt_ShellOrig": c_r2_o,
            "R2_Ciura_lt_Knuth": c_r2_k,
            "R3_Ciura_lt_Knuth": c_r3_k,
            "R3_Ciura_lt_Insertion": c_r3_ins,
        },
        "summary": summary,
        "ttests": ttests,
    }
    base_dir = Path(__file__).parent
    (base_dir / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    colors = {"Ciura": "#2563eb", "Knuth": "#16a34a", "Shell-Orig": "#f97316", "Insertion": "#dc2626"}
    names = ["Ciura", "Knuth", "Shell-Orig", "Insertion"]
    titles = ["R1: Uniform Random (log)", "R2: Odd-Even Adversarial (log)", "R3: Nearly Sorted (linear)"]
    for idx, (ax, r, title) in enumerate(zip(axes, regimes, titles)):
        means = [summary[r][a]["mean"] for a in names]
        stds = [summary[r][a]["std"] for a in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=[colors[a] for a in names], alpha=0.9, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Exact Comparisons (lower is better)", fontsize=9.5)
        if idx < 2:
            ax.set_yscale("log")
            ax.set_ylim(1000, max(means) * 2.8)
            for b, m in zip(bars, means):
                ax.text(b.get_x() + b.get_width() / 2, m * 1.18, f"{int(round(m)):,}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        else:
            ax.set_ylim(0, max(means) * 1.25)
            for b, m in zip(bars, means):
                ax.text(b.get_x() + b.get_width() / 2, m + max(stds) + 180, f"{int(round(m)):,}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"Shell Sort Ciura vs Knuth / Shell-Orig / Insertion (12 Seeds, N={n}) | Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P12_DONE verdict={verdict} R1(Ciura={summary['R1_UniformRandom']['Ciura']['mean']:.0f},Knuth={summary['R1_UniformRandom']['Knuth']['mean']:.0f}) R2(Ciura={summary['R2_OddEvenAdversarial']['Ciura']['mean']:.0f},Orig={summary['R2_OddEvenAdversarial']['Shell-Orig']['mean']:.0f}) R3(Ciura={summary['R3_NearlySorted']['Ciura']['mean']:.0f},Ins={summary['R3_NearlySorted']['Insertion']['mean']:.0f})")

if __name__ == "__main__":
    main()
