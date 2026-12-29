"""Run Magnitude vs Wanda vs SparseGPT pruning benchmark (50% unstructured & 2:4)."""
from __future__ import annotations

import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pruning_methods import (
    evaluate_pruned,
    generate_layer_problem,
    prune_magnitude,
    prune_sparsegpt,
    prune_wanda,
)

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def run_all() -> dict:
    regimes = ["isotropic", "outlier_channels", "correlated_outliers"]
    modes = ["unstructured", "2:4"]
    methods = ["Magnitude", "Wanda", "SparseGPT"]
    seeds = [0, 1, 2, 3, 4]

    records = []
    for mode in modes:
        for regime in regimes:
            for m in methods:
                mses, cosines, spars = [], [], []
                for s in seeds:
                    W, X_cal, X_eval = generate_layer_problem(regime, seed=s)
                    if m == "Magnitude":
                        W_hat = prune_magnitude(W, sparsity=0.5, mode=mode)
                    elif m == "Wanda":
                        W_hat = prune_wanda(W, X_cal, sparsity=0.5, mode=mode)
                    elif m == "SparseGPT":
                        W_hat = prune_sparsegpt(W, X_cal, sparsity=0.5, mode=mode)
                    else:
                        raise ValueError(m)
                    ev = evaluate_pruned(W, W_hat, X_eval)
                    mses.append(ev["mse"])
                    cosines.append(ev["cosine"])
                    spars.append(ev["sparsity"])
                records.append({
                    "mode": mode,
                    "regime": regime,
                    "method": m,
                    "mse_mean": float(np.mean(mses)),
                    "mse_std": float(np.std(mses)),
                    "cosine_mean": float(np.mean(cosines)),
                    "sparsity_mean": float(np.mean(spars)),
                })

    out = {"d_in": 256, "d_out": 128, "n_cal": 1024, "n_eval": 512, "seeds": len(seeds), "records": records}
    with open(os.path.join(RESULTS_DIR, "pruning_metrics.json"), "w") as f:
        json.dump(out, f, indent=2)

    plot_results(records, regimes)
    return out


def plot_results(records: list[dict], regimes: list[str]) -> None:
    colors = {"Magnitude": "#ef4444", "Wanda": "#2563eb", "SparseGPT": "#10b981"}
    labels_x = ["Isotropic\nGaussian", "Outlier\nChannels (10x)", "AR(1) Correlated\n+ Outliers"]
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0), dpi=160, sharey=True)

    x = np.arange(len(regimes))
    width = 0.25
    for idx_m, mode in enumerate(["unstructured", "2:4"]):
        ax = axes[idx_m]
        for j, m in enumerate(["Magnitude", "Wanda", "SparseGPT"]):
            sub = [next(r for r in records if r["mode"] == mode and r["regime"] == reg and r["method"] == m) for reg in regimes]
            means = [r["mse_mean"] for r in sub]
            stds = [r["mse_std"] for r in sub]
            bars = ax.bar(x + (j - 1) * width, means, width, yerr=stds, capsize=3, label=m, color=colors[m], alpha=0.92)
            for b, val in zip(bars, means):
                ax.annotate(f"{val:.3f}", (b.get_x() + b.get_width() / 2, val), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=7.5)
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(labels_x, fontsize=9.5)
        title = "50% Unstructured Pruning" if mode == "unstructured" else "2:4 Semi-Structured Pruning"
        ax.set_title(title, fontsize=11, fontweight="bold")
        if idx_m == 0:
            ax.set_ylabel("Held-Out Output MSE (log scale, mean +/- 1 SD)")
        ax.grid(True, axis="y", which="both", alpha=0.25)

    handles, lbls = axes[0].get_legend_handles_labels()
    fig.legend(handles, lbls, loc="lower center", ncol=3, frameon=True, fontsize=9.5, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Post-Training LLM Weight Pruning: Magnitude vs Wanda vs SparseGPT (d_in=256, d_out=128)", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "pruning_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    out = run_all()
    print(f"Saved P02 pruning benchmark ({len(out['records'])} records)")
    for r in out["records"]:
        print(f"  [{r['mode']:12s} | {r['regime']:19s}] {r['method']:9s} mse={r['mse_mean']:.4f}+/-{r['mse_std']:.4f} cos={r['cosine_mean']:.4f}")
