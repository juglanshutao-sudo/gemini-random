#!/usr/bin/env python3
"""Exploratory R&D Lab: Latin Hypercube Sampling vs Crude MC, Antithetic Variates & Randomized Halton QMC in 4D."""
from __future__ import annotations
import json, math, random
from pathlib import Path
from typing import Callable, Dict, List, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8141, 8153))  # 12 seeds
T_CRIT_DF11 = 2.201
N_SAMPLES = 512
N_REPS_PER_SEED = 10  # compute RMSE over 10 independent draws per seed
DIM = 4
PRIMES = [2, 3, 5, 7]

def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def mean_std(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / max(1, len(vals) - 1)
    return m, math.sqrt(v)

def van_der_corput(n: int, base: int) -> float:
    vdc, denom = 0.0, 1.0
    while n > 0:
        denom *= base
        n, rem = divmod(n, base)
        vdc += rem / denom
    return vdc

HALTON_BASE = [[van_der_corput(i + 1, PRIMES[d]) for d in range(DIM)] for i in range(N_SAMPLES)]

# --- 4 Samplers on [0,1]^4 ---
def est_crude_mc(fn: Callable[[List[float]], float], rng: random.Random) -> float:
    acc = 0.0
    for _ in range(N_SAMPLES):
        acc += fn([rng.random() for _ in range(DIM)])
    return acc / N_SAMPLES

def est_antithetic(fn: Callable[[List[float]], float], rng: random.Random) -> float:
    half = N_SAMPLES // 2
    acc = 0.0
    for _ in range(half):
        u = [rng.random() for _ in range(DIM)]
        v = [1.0 - x for x in u]
        acc += fn(u) + fn(v)
    return acc / N_SAMPLES

def est_lhs(fn: Callable[[List[float]], float], rng: random.Random) -> float:
    cols = []
    for _ in range(DIM):
        perm = list(range(N_SAMPLES))
        rng.shuffle(perm)
        cols.append([(p + rng.random()) / N_SAMPLES for p in perm])
    acc = 0.0
    for i in range(N_SAMPLES):
        acc += fn([cols[d][i] for d in range(DIM)])
    return acc / N_SAMPLES

def est_halton_qmc(fn: Callable[[List[float]], float], rng: random.Random) -> float:
    shift = [rng.random() for _ in range(DIM)]
    acc = 0.0
    for i in range(N_SAMPLES):
        pt = [(HALTON_BASE[i][d] + shift[d]) % 1.0 for d in range(DIM)]
        acc += fn(pt)
    return acc / N_SAMPLES

# --- 3 Exact-Integral 4D Regimes ---
def f_additive(x: List[float]) -> float:
    return sum(math.exp(v) for v in x)
EXACT_A = DIM * (math.e - 1.0)

def f_sym_quad(x: List[float]) -> float:
    # Even around 0.5: f(u) == f(1-u), so Antithetic pairs are 100% positively correlated!
    return sum((v - 0.5) ** 2 for v in x)
EXACT_B = DIM / 12.0

def f_osc_interact(x: List[float]) -> float:
    # Pure high-frequency non-additive 4D product: integral over [0,1]^4 is 0.0
    p = 1.0
    for v in x:
        p *= math.cos(4.0 * math.pi * v)
    return p
EXACT_C = 0.0

def main() -> None:
    regimes = [
        ("A_smooth_additive_4D", f_additive, EXACT_A),
        ("B_symmetric_quadratic_4D", f_sym_quad, EXACT_B),
        ("C_oscillatory_interaction_4D", f_osc_interact, EXACT_C),
    ]
    methods = [
        ("lhs", est_lhs),
        ("crude_mc", est_crude_mc),
        ("antithetic", est_antithetic),
        ("halton_qmc", est_halton_qmc),
    ]
    rmse_map = {r[0]: {m[0]: [] for m in methods} for r in regimes}
    for rname, fn, exact in regimes:
        for s in SEEDS:
            for idx, (mname, est_fn) in enumerate(methods):
                rng = random.Random(s * 100 + idx)
                sq_errs = []
                for _ in range(N_REPS_PER_SEED):
                    est = est_fn(fn, rng)
                    sq_errs.append((est - exact) ** 2)
                rmse_map[rname][mname].append(math.sqrt(sum(sq_errs) / len(sq_errs)))

    summary = {}
    ttests = {}
    for rname, _, exact in regimes:
        summary[rname] = {"exact_integral": round(exact, 6)}
        ttests[rname] = {}
        for mname, _ in methods:
            mu, sd = mean_std(rmse_map[rname][mname])
            summary[rname][mname] = {"mean_rmse": round(mu, 6), "std_rmse": round(sd, 6)}
        for b in ["crude_mc", "antithetic", "halton_qmc"]:
            ttests[rname][f"lhs_vs_{b}"] = paired_t_df11(rmse_map[rname]["lhs"], rmse_map[rname][b])

    lhs_beats_mc_a = ttests["A_smooth_additive_4D"]["lhs_vs_crude_mc"]["significant"] and ttests["A_smooth_additive_4D"]["lhs_vs_crude_mc"]["mean_diff"] < 0
    lhs_beats_anti_b = ttests["B_symmetric_quadratic_4D"]["lhs_vs_antithetic"]["significant"] and ttests["B_symmetric_quadratic_4D"]["lhs_vs_antithetic"]["mean_diff"] < 0
    lhs_beats_mc_c = ttests["C_oscillatory_interaction_4D"]["lhs_vs_crude_mc"]["significant"] and ttests["C_oscillatory_interaction_4D"]["lhs_vs_crude_mc"]["mean_diff"] < 0
    if lhs_beats_mc_a and lhs_beats_anti_b and not lhs_beats_mc_c:
        verdict = "有条件成立"
    elif lhs_beats_mc_a and lhs_beats_anti_b and lhs_beats_mc_c:
        verdict = "成立"
    else:
        verdict = "部分成立"

    results = {
        "project": "latin-hypercube-vs-stratified-antithetic-mc-lab--gem81d6--p13",
        "seeds": SEEDS,
        "n_samples": N_SAMPLES,
        "summary_rmse": summary,
        "paired_t_tests_df11": ttests,
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.7), dpi=150)
    titles = [
        "Regime A: Smooth Additive 4D",
        "Regime B: Symmetric Quadratic 4D",
        "Regime C: Oscillatory Interaction 4D",
    ]
    mnames = ["lhs", "crude_mc", "antithetic", "halton_qmc"]
    labels = ["LHS", "Crude MC", "Antithetic", "Halton QMC"]
    colors = ["#2563eb", "#dc2626", "#d97706", "#059669"]
    for ax, (rname, _, _), title in zip(axes, regimes, titles):
        means = [summary[rname][m]["mean_rmse"] for m in mnames]
        stds = [summary[rname][m]["std_rmse"] for m in mnames]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        top = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top * 1.26)
        for bar, mu, sd in zip(bars, means, stds):
            lbl = f"{mu:.2e}" if mu < 1e-3 else f"{mu:.4f}"
            ax.text(bar.get_x() + bar.get_width() / 2, mu + sd + top * 0.03,
                    lbl, ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel("Integration RMSE (lower is better)", fontsize=8.5)
        ax.tick_params(axis="x", labelsize=8.5, rotation=12)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
    fig.suptitle(f"4D Monte Carlo Variance Reduction (N=512, 12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P13_DONE verdict={VERDICT_EN[verdict]} A={summary['A_smooth_additive_4D']} B={summary['B_symmetric_quadratic_4D']}")

if __name__ == "__main__":
    main()
