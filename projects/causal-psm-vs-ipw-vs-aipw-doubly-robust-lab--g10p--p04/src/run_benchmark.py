"""Run P04 Causal ATE V2 benchmark (40 seeds, correlated propensity misspecification, non-occluded charts)."""
from __future__ import annotations
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from causal_ate import generate_causal_data, estimate_all

RESULTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    true_ate = 2.0
    regimes = ["both_correct", "outcome_misspecified", "propensity_misspecified", "positivity_stress"]
    estimators = ["Naive", "PSM", "IPW", "AIPW"]
    seeds = 40

    summary = {}
    for reg in regimes:
        per_est = {e: [] for e in estimators}
        for s in range(seeds):
            X, T, Y = generate_causal_data(1500, reg, true_ate=true_ate, seed=200 + s)
            res = estimate_all(X, T, Y)
            for e in estimators:
                per_est[e].append(res[e])
        summary[reg] = {}
        for e in estimators:
            arr = np.array(per_est[e])
            err = arr - true_ate
            summary[reg][e] = {
                "mean": float(np.mean(arr)),
                "bias": float(np.mean(err)),
                "sd": float(np.std(arr, ddof=1)),
                "rmse": float(np.sqrt(np.mean(err ** 2))),
            }

    ns = [250, 500, 1000, 2000, 4000]
    conv = {e: [] for e in estimators}
    for n in ns:
        errs = {e: [] for e in estimators}
        for s in range(30):
            X, T, Y = generate_causal_data(n, "propensity_misspecified", true_ate=true_ate, seed=600 + s)
            res = estimate_all(X, T, Y)
            for e in estimators:
                errs[e].append((res[e] - true_ate) ** 2)
        for e in estimators:
            conv[e].append(float(np.sqrt(np.mean(errs[e]))))

    payload = {"true_ate": true_ate, "seeds": seeds, "regimes": summary, "convergence_ns": ns, "convergence_rmse": conv}
    (RESULTS_DIR / "causal_metrics.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    colors = {"Naive": "#e63946", "PSM": "#f4a261", "IPW": "#2a9d8f", "AIPW": "#1d3557"}
    fig, axes = plt.subplots(1, 3, figsize=(17.0, 5.4), dpi=160)
    fig.suptitle("Causal Inference ATE Lab (V2): Naive vs PSM vs Hajek IPW vs AIPW Doubly Robust (True ATE = 2.0, 40 Seeds)", fontsize=12.6, fontweight="bold", y=0.98)

    # Panel 1: Log-scale RMSE by Regime so Naive doesn't crush AIPW/IPW separation
    ax = axes[0]
    rlabels = ["Both\nCorrect", "Outcome\nMisspec", "Propensity\nMisspec", "Positivity\nStress"]
    x = np.arange(len(regimes))
    w = 0.19
    for i, e in enumerate(estimators):
        rmses = [summary[r][e]["rmse"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, rmses, w, color=colors[e], label=e, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=9)
    ax.set_yscale("log")
    ax.set_ylim(0.03, 8.0)
    ax.set_ylabel("ATE RMSE (log, lower is better)")
    ax.set_title("RMSE Across 4 Regimes (Log Scale)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.3, loc="upper left", ncol=2)

    # Panel 2: Mean Estimate +/- 1 SD with legend placed cleanly in upper left (non-occluding)
    ax = axes[1]
    for i, e in enumerate(estimators):
        means = [summary[r][e]["mean"] for r in regimes]
        sds = [summary[r][e]["sd"] for r in regimes]
        ax.errorbar(x + (i - 1.5) * 0.14, means, yerr=sds, fmt="o", capsize=3.2, color=colors[e], label=e)
    ax.axhline(true_ate, color="#111", ls="--", lw=1.3, label="True ATE = 2.0")
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=9)
    ax.set_ylim(0.8, 6.4)
    ax.set_ylabel("Estimated ATE (mean +/- 1 SD)")
    ax.set_title("Bias & Spread vs True ATE", fontsize=11, fontweight="bold")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2, loc="upper left")

    # Panel 3: Convergence under propensity_misspecified (30 seeds, explicit x ticks)
    ax = axes[2]
    for e in estimators:
        ax.loglog(ns, conv[e], marker="o", lw=2.1, color=colors[e], label=e)
    ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns], fontsize=8.5)
    ax.set_title("Propensity-Misspecified Convergence\n(AIPW Consistency vs IPW/PSM Persistent Bias)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Sample Size N (log)")
    ax.set_ylabel("ATE RMSE (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.3, loc="lower left")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "causal_benchmark.png", dpi=160)
    plt.close(fig)

    print("Saved P04 V2 causal benchmark")
    for r in regimes:
        print(f"--- {r} ---")
        for e in estimators:
            d = summary[r][e]
            print(f"  {e:6s} mean={d['mean']:.3f} bias={d['bias']:+.3f} rmse={d['rmse']:.3f}")


if __name__ == "__main__":
    main()
