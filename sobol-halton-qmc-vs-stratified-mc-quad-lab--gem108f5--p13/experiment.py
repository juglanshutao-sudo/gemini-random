#!/usr/bin/env python3
"""
Exploratory R&D Experiment (Batch 108, P13 — V3):
Scrambled Sobol QMC & Randomized Halton QMC vs Latin Hypercube (LHS)
and Standard Monte Carlo on Smooth d=4 and Higher-Dimensional d=12 Integrals (12 seeds).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import qmc

SEEDS = list(range(10801, 10813))
NS = [256, 1024, 4096]
PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
T_CRIT_DF11 = 2.201


def separable_exp_exact(c: np.ndarray) -> float:
    """Smooth separable exponential integrand: f(x) = prod_j exp(-c_j * x_j) on [0,1]^d.
    Exact integral = prod_j (1 - exp(-c_j)) / c_j (with limit 1 when c_j == 0).
    """
    factors = np.where(np.abs(c) < 1e-15, 1.0, (1.0 - np.exp(-c)) / np.where(np.abs(c) < 1e-15, 1.0, c))
    return float(np.prod(factors))


def eval_integrand(X: np.ndarray, c: np.ndarray) -> np.ndarray:
    return np.exp(-(X @ c))


def halton_sequence(n: int, d: int) -> np.ndarray:
    pts = np.zeros((n, d), dtype=np.float64)
    for j in range(d):
        base = PRIMES[j]
        for i in range(n):
            f = 1.0
            r = 0.0
            idx = i + 1
            while idx > 0:
                f /= base
                r += f * (idx % base)
                idx //= base
            pts[i, j] = r
    return pts


def sample_sobol_scrambled(seed: int, n: int, d: int) -> np.ndarray:
    """Owen-scrambled Sobol sequence via scipy.stats.qmc.Sobol (exact power-of-2 balance)."""
    m_pow = int(round(math.log2(n)))
    assert (1 << m_pow) == n, "Sobol sample size n must be a power of 2"
    sampler = qmc.Sobol(d=d, scramble=True, seed=seed)
    return sampler.random_base2(m=m_pow)


def sample_lhs(rng: np.random.Generator, n: int, d: int) -> np.ndarray:
    pts = np.zeros((n, d), dtype=np.float64)
    for j in range(d):
        perm = rng.permutation(n)
        u = rng.random(n)
        pts[:, j] = (perm + u) / n
    return pts


def paired_t_test(a: list[float], b: list[float]) -> dict[str, float | bool]:
    diffs = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(diffs)
    mean_d = float(np.mean(diffs))
    sd_d = float(np.std(diffs, ddof=1))
    if sd_d == 0.0:
        t_stat = 0.0 if mean_d == 0.0 else math.copysign(1e6, mean_d)
        sig = mean_d != 0.0
    else:
        se = sd_d / math.sqrt(n)
        t_stat = mean_d / se
        sig = abs(t_stat) > T_CRIT_DF11
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "df": n - 1,
        "t_crit": T_CRIT_DF11,
        "significant": sig,
    }


def run() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["Sobol-QMC", "Halton-QMC", "LHS", "Standard-MC"]

    halton_d4 = halton_sequence(max(NS), 4)
    halton_d12 = halton_sequence(max(NS), 12)

    c4 = np.array([1.2, 0.9, 0.7, 0.5], dtype=np.float64)
    exact4 = separable_exp_exact(c4)
    c12 = np.linspace(1.2, 0.25, 12, dtype=np.float64)
    exact12 = separable_exp_exact(c12)

    errs_d4 = {n: {m: [] for m in methods} for n in NS}
    errs_d12 = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        shift4 = rng.random(4)
        for n in NS:
            xs = sample_sobol_scrambled(seed + n, n, 4)
            xh = (halton_d4[:n] + shift4) % 1.0
            xl = sample_lhs(rng, n, 4)
            xm = rng.random((n, 4))
            errs_d4[n]["Sobol-QMC"].append(max(abs(float(np.mean(eval_integrand(xs, c4))) - exact4), 1e-16))
            errs_d4[n]["Halton-QMC"].append(max(abs(float(np.mean(eval_integrand(xh, c4))) - exact4), 1e-16))
            errs_d4[n]["LHS"].append(max(abs(float(np.mean(eval_integrand(xl, c4))) - exact4), 1e-16))
            errs_d4[n]["Standard-MC"].append(max(abs(float(np.mean(eval_integrand(xm, c4))) - exact4), 1e-16))

        shift12 = rng.random(12)
        n12 = 4096
        xs12 = sample_sobol_scrambled(seed + 12000, n12, 12)
        xh12 = (halton_d12[:n12] + shift12) % 1.0
        xl12 = sample_lhs(rng, n12, 12)
        xm12 = rng.random((n12, 12))
        errs_d12["Sobol-QMC"].append(max(abs(float(np.mean(eval_integrand(xs12, c12))) - exact12), 1e-16))
        errs_d12["Halton-QMC"].append(max(abs(float(np.mean(eval_integrand(xh12, c12))) - exact12), 1e-16))
        errs_d12["LHS"].append(max(abs(float(np.mean(eval_integrand(xl12, c12))) - exact12), 1e-16))
        errs_d12["Standard-MC"].append(max(abs(float(np.mean(eval_integrand(xm12, c12))) - exact12), 1e-16))

    summary_d4 = {
        str(n): {
            m: {
                "rmse": float(np.sqrt(np.mean(np.square(errs_d4[n][m])))),
                "mae": float(np.mean(errs_d4[n][m])),
                "mae_std": float(np.std(errs_d4[n][m], ddof=1)),
            }
            for m in methods
        }
        for n in NS
    }
    summary_d12 = {
        m: {
            "rmse": float(np.sqrt(np.mean(np.square(errs_d12[m])))),
            "mae": float(np.mean(errs_d12[m])),
            "mae_std": float(np.std(errs_d12[m], ddof=1)),
        }
        for m in methods
    }

    t_sobol_vs_mc_d4 = paired_t_test(
        [math.log10(x) for x in errs_d4[4096]["Sobol-QMC"]],
        [math.log10(x) for x in errs_d4[4096]["Standard-MC"]],
    )
    t_sobol_vs_lhs_d4 = paired_t_test(
        [math.log10(x) for x in errs_d4[4096]["Sobol-QMC"]],
        [math.log10(x) for x in errs_d4[4096]["LHS"]],
    )
    t_halton_vs_mc_d4 = paired_t_test(
        [math.log10(x) for x in errs_d4[4096]["Halton-QMC"]],
        [math.log10(x) for x in errs_d4[4096]["Standard-MC"]],
    )
    t_halton_vs_lhs_d4 = paired_t_test(
        [math.log10(x) for x in errs_d4[4096]["Halton-QMC"]],
        [math.log10(x) for x in errs_d4[4096]["LHS"]],
    )
    t_sobol_vs_mc_d12 = paired_t_test(
        [math.log10(x) for x in errs_d12["Sobol-QMC"]],
        [math.log10(x) for x in errs_d12["Standard-MC"]],
    )
    t_halton_vs_mc_d12 = paired_t_test(
        [math.log10(x) for x in errs_d12["Halton-QMC"]],
        [math.log10(x) for x in errs_d12["Standard-MC"]],
    )

    gain_sobol_d4 = summary_d4["4096"]["Standard-MC"]["rmse"] / summary_d4["4096"]["Sobol-QMC"]["rmse"]
    gain_sobol_d12 = summary_d12["Standard-MC"]["rmse"] / summary_d12["Sobol-QMC"]["rmse"]
    gain_halton_d4 = summary_d4["4096"]["Standard-MC"]["rmse"] / summary_d4["4096"]["Halton-QMC"]["rmse"]
    gain_halton_d12 = summary_d12["Standard-MC"]["rmse"] / summary_d12["Halton-QMC"]["rmse"]

    sobol_beats_all_d4 = (
        t_sobol_vs_mc_d4["significant"] and t_sobol_vs_mc_d4["mean_diff"] < 0
        and t_sobol_vs_lhs_d4["significant"] and t_sobol_vs_lhs_d4["mean_diff"] < 0
    )
    halton_beats_all_d4 = (
        t_halton_vs_mc_d4["significant"] and t_halton_vs_mc_d4["mean_diff"] < 0
        and t_halton_vs_lhs_d4["significant"] and t_halton_vs_lhs_d4["mean_diff"] < 0
    )
    if not (sobol_beats_all_d4 or halton_beats_all_d4):
        verdict = "已否证"
    elif sobol_beats_all_d4 and halton_beats_all_d4:
        verdict = "有条件成立" if (gain_sobol_d12 < 0.5 * gain_sobol_d4 or gain_halton_d12 < 0.5 * gain_halton_d4) else "成立"
    else:
        verdict = "部分成立"

    payload = {
        "experiment": "sobol-halton-qmc-vs-stratified-mc-quad-lab",
        "integrand": "separable_exp: prod_j exp(-c_j * x_j) on [0,1]^d",
        "seeds": SEEDS,
        "ns": NS,
        "exact_d4": exact4,
        "exact_d12": exact12,
        "rmse_gain_sobol_vs_mc_d4": gain_sobol_d4,
        "rmse_gain_sobol_vs_mc_d12": gain_sobol_d12,
        "rmse_gain_halton_vs_mc_d4": gain_halton_d4,
        "rmse_gain_halton_vs_mc_d12": gain_halton_d12,
        "verdict": verdict,
        "tests": {
            "d4_n4096_log10err_sobol_vs_mc": t_sobol_vs_mc_d4,
            "d4_n4096_log10err_sobol_vs_lhs": t_sobol_vs_lhs_d4,
            "d4_n4096_log10err_halton_vs_mc": t_halton_vs_mc_d4,
            "d4_n4096_log10err_halton_vs_lhs": t_halton_vs_lhs_d4,
            "d12_n4096_log10err_sobol_vs_mc": t_sobol_vs_mc_d12,
            "d12_n4096_log10err_halton_vs_mc": t_halton_vs_mc_d12,
        },
        "summary_d4": summary_d4,
        "summary_d12": summary_d12,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot with clean integer x-ticks and positive-clipped error bars
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    colors = {"Sobol-QMC": "#7c3aed", "Halton-QMC": "#0284c7", "LHS": "#f59e0b", "Standard-MC": "#dc2626"}

    ax = axes[0]
    for m in methods:
        ys = np.array([summary_d4[str(n)][m]["rmse"] for n in NS])
        ax.loglog(NS, ys, marker="o", linewidth=2.2, label=m, color=colors[m])
    ax.set_xticks(NS)
    ax.set_xticklabels([str(n) for n in NS])
    ax.minorticks_off()
    ax.set_xlabel("Sample Size N (log scale)")
    ax.set_ylabel("RMSE (log scale)")
    ax.set_title("d=4 Convergence Rate (12 seeds)")
    ax.grid(True, which="major", alpha=0.35)
    ax.legend(fontsize=8)

    ax = axes[1]
    means4 = np.array([summary_d4["4096"][m]["mae"] for m in methods])
    stds4 = np.array([summary_d4["4096"][m]["mae_std"] for m in methods])
    low4 = np.minimum(stds4, means4 * 0.75)
    ax.bar(methods, means4, yerr=[low4, stds4], capsize=4, color=[colors[m] for m in methods], alpha=0.88)
    ax.set_yscale("log")
    ax.set_ylabel("MAE +/- SD (log scale)")
    ax.set_title("d=4 Error at N=4096")
    ax.tick_params(axis="x", labelsize=8.5)
    ax.grid(True, axis="y", alpha=0.3)

    ax = axes[2]
    means12 = np.array([summary_d12[m]["mae"] for m in methods])
    stds12 = np.array([summary_d12[m]["mae_std"] for m in methods])
    low12 = np.minimum(stds12, means12 * 0.75)
    ax.bar(methods, means12, yerr=[low12, stds12], capsize=4, color=[colors[m] for m in methods], alpha=0.88)
    ax.set_yscale("log")
    ax.set_ylabel("MAE +/- SD (log scale)")
    ax.set_title("d=12 Error at N=4096 (High-Dim)")
    ax.tick_params(axis="x", labelsize=8.5)
    ax.grid(True, axis="y", alpha=0.3)

    fig.suptitle("Quasi-Monte Carlo (Scrambled Sobol & Halton) vs LHS & Standard MC (12 seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)

    print(f"P13_DONE verdict={verdict} sobol_gain_d4={gain_sobol_d4:.2f}x sobol_gain_d12={gain_sobol_d12:.2f}x halton_gain_d4={gain_halton_d4:.2f}x halton_gain_d12={gain_halton_d12:.2f}x")
    for m in methods:
        print(f"  {m:12s} d4@4096 RMSE={summary_d4['4096'][m]['rmse']:.2e} | d12@4096 RMSE={summary_d12[m]['rmse']:.2e}")
    print(f"  t_d4(Sobol vs MC)={t_sobol_vs_mc_d4['t_stat']:.2f}, t_d4(Sobol vs LHS)={t_sobol_vs_lhs_d4['t_stat']:.2f}, t_d12(Sobol vs MC)={t_sobol_vs_mc_d12['t_stat']:.2f}")


if __name__ == "__main__":
    run()
