#!/usr/bin/env python3
"""Batch 96 P11 Exploratory Lab: Benjamini-Hochberg (FDR) vs Bonferroni, Holm-Bonferroni, Unadjusted."""
from __future__ import annotations
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))  # 12 seeds
M = 500
ALPHA = 0.05
T_CRIT_DF11 = 2.201


def normal_two_sided_p(z: np.ndarray) -> np.ndarray:
    return np.vectorize(lambda x: math.erfc(abs(x) / math.sqrt(2.0)))(z)


def reject_unadjusted(p: np.ndarray, alpha: float) -> np.ndarray:
    return p <= alpha


def reject_bonferroni(p: np.ndarray, alpha: float) -> np.ndarray:
    return p <= (alpha / len(p))


def reject_holm(p: np.ndarray, alpha: float) -> np.ndarray:
    m = len(p)
    order = np.argsort(p)
    rej = np.zeros(m, dtype=bool)
    for k, idx in enumerate(order):
        if p[idx] <= alpha / (m - k):
            rej[idx] = True
        else:
            break
    return rej


def reject_bh(p: np.ndarray, alpha: float) -> np.ndarray:
    m = len(p)
    order = np.argsort(p)
    p_sorted = p[order]
    thresholds = alpha * (np.arange(1, m + 1) / m)
    passed = np.where(p_sorted <= thresholds)[0]
    rej = np.zeros(m, dtype=bool)
    if len(passed) > 0:
        rej[order[: passed[-1] + 1]] = True
    return rej


def paired_t_stat(a: list[float], b: list[float]) -> dict[str, float]:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    t_val = mean_d / (sd_d / math.sqrt(len(diff))) if sd_d > 1e-12 else 0.0
    return {"mean_diff": round(mean_d, 6), "sd_diff": round(sd_d, 6), "t_stat": round(t_val, 4), "significant": abs(t_val) > T_CRIT_DF11}


def eval_regime(rng: np.random.Generator, corr: float, n_reps: int = 30) -> dict[str, dict[str, float]]:
    methods = {"Unadjusted": reject_unadjusted, "Bonferroni": reject_bonferroni, "Holm": reject_holm, "BH-FDR": reject_bh}
    acc = {k: {"power": [], "fdr": [], "fwer": []} for k in methods}
    n_alt = int(0.15 * M)
    is_alt = np.zeros(M, dtype=bool)
    is_alt[:n_alt] = True
    block_size = 25
    for _ in range(n_reps):
        if corr == 0.0:
            z = rng.standard_normal(M)
        else:
            z = np.empty(M)
            for b in range(0, M, block_size):
                shared = rng.standard_normal()
                z[b:b+block_size] = math.sqrt(corr) * shared + math.sqrt(1.0 - corr) * rng.standard_normal(block_size)
        z[:n_alt] += 2.8
        p = normal_two_sided_p(z)
        for name, fn in methods.items():
            rej = fn(p, ALPHA)
            tp = int(np.sum(rej & is_alt))
            fp = int(np.sum(rej & (~is_alt)))
            total_r = tp + fp
            acc[name]["power"].append(tp / n_alt)
            acc[name]["fdr"].append(fp / total_r if total_r > 0 else 0.0)
            acc[name]["fwer"].append(1.0 if fp > 0 else 0.0)
    return {k: {m: float(np.mean(v)) for m, v in d.items()} for k, d in acc.items()}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = {"independent": 0.0, "block_corr_0.6": 0.6}
    per_seed = {r: {m: {"power": [], "fdr": [], "fwer": []} for m in ["Unadjusted", "Bonferroni", "Holm", "BH-FDR"]} for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for rname, rho in regimes.items():
            res = eval_regime(rng, rho, n_reps=30)
            for m, metrics in res.items():
                for k, v in metrics.items():
                    per_seed[rname][m][k].append(v)

    summary = {}
    for rname in regimes:
        summary[rname] = {}
        for m in ["Unadjusted", "Bonferroni", "Holm", "BH-FDR"]:
            summary[rname][m] = {
                k: {"mean": round(float(np.mean(v)), 5), "sd": round(float(np.std(v, ddof=1)), 5)}
                for k, v in per_seed[rname][m].items()
            }

    t_power_ind = paired_t_stat(per_seed["independent"]["BH-FDR"]["power"], per_seed["independent"]["Holm"]["power"])
    t_power_corr = paired_t_stat(per_seed["block_corr_0.6"]["BH-FDR"]["power"], per_seed["block_corr_0.6"]["Holm"]["power"])
    bh_fdr_ind = summary["independent"]["BH-FDR"]["fdr"]["mean"]
    bh_fdr_corr = summary["block_corr_0.6"]["BH-FDR"]["fdr"]["mean"]
    bh_fwer_ind = summary["independent"]["BH-FDR"]["fwer"]["mean"]

    if t_power_ind["significant"] and t_power_ind["mean_diff"] >= 0.25 and bh_fdr_ind <= 0.055 and bh_fdr_corr <= 0.06:
        verdict = "有条件成立" if bh_fwer_ind > 0.50 else "成立"
    else:
        verdict = "部分成立"

    results = {
        "batch": "20270101-gem-96t2",
        "project": "P11",
        "hypothesis": "Under m=500 tests (15% signal, mu=2.8, alpha=0.05), Benjamini-Hochberg achieves >= +0.25 absolute power gain over Holm-Bonferroni while keeping empirical FDR <= 0.055, at the cost of high FWER.",
        "scope_note": "Block-correlated regime uses positive equicorrelated blocks (rho=0.6, block_size=25, PRDS satisfied); negative/arbitrary dependence requires Benjamini-Yekutieli (2001).",
        "seeds": SEEDS,
        "summary": summary,
        "paired_t_tests_df11": {
            "bh_vs_holm_power_independent": t_power_ind,
            "bh_vs_holm_power_block_corr": t_power_corr,
        },
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-metric grouped bar chart: Power, Empirical FDR, Empirical FWER
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0), constrained_layout=True)
    methods = ["Unadjusted", "Bonferroni", "Holm", "BH-FDR"]
    x = np.arange(len(methods))
    w = 0.26
    for ax, rname, title in zip(axes, ["independent", "block_corr_0.6"], ["Independent Tests (rho=0.0)", "Block-Correlated PRDS (rho=0.6)"]):
        pw = [summary[rname][m]["power"]["mean"] for m in methods]
        pw_sd = [summary[rname][m]["power"]["sd"] for m in methods]
        fdr = [summary[rname][m]["fdr"]["mean"] for m in methods]
        fdr_sd = [summary[rname][m]["fdr"]["sd"] for m in methods]
        fwer = [summary[rname][m]["fwer"]["mean"] for m in methods]
        fwer_sd = [summary[rname][m]["fwer"]["sd"] for m in methods]
        b1 = ax.bar(x - w, pw, w, yerr=pw_sd, capsize=2.5, label="Power (TPR)", color="#2563eb")
        b2 = ax.bar(x, fdr, w, yerr=fdr_sd, capsize=2.5, label="Empirical FDR", color="#f97316")
        b3 = ax.bar(x + w, fwer, w, yerr=fwer_sd, capsize=2.5, label="Empirical FWER", color="#9333ea")
        ax.axhline(ALPHA, color="#dc2626", linestyle="--", linewidth=1.2, label="Target alpha = 0.05")
        ax.set_xticks(x)
        ax.set_xticklabels(methods, fontsize=9)
        ax.set_ylim(0, 1.18)
        ax.set_ylabel("Rate")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(axis="y", alpha=0.25)
        for bars, sds in [(b1, pw_sd), (b2, fdr_sd), (b3, fwer_sd)]:
            for rect, sd in zip(bars, sds):
                ax.text(rect.get_x() + rect.get_width()/2, rect.get_height() + sd + 0.018, f"{rect.get_height():.2f}", ha="center", va="bottom", fontsize=7.5)
        ax.legend(fontsize=8, loc="upper center", ncol=2)
    EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    en_verdict = EN_VERDICT.get(verdict, verdict)
    fig.suptitle(f"P11 Multiple Testing Benchmark (m={M}, 12 Seeds) — Verdict: {en_verdict}", fontsize=12, fontweight="bold")
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    print(f"P11 DONE: verdict={verdict}, BH_power_ind={summary['independent']['BH-FDR']['power']['mean']:.3f}, BH_fdr_ind={bh_fdr_ind:.4f}, BH_fwer_ind={bh_fwer_ind:.3f}, t={t_power_ind['t_stat']}")


if __name__ == "__main__":
    main()
