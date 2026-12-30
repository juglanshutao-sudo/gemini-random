#!/usr/bin/env python3
"""Benchmark runner for Semi-Supervised Learning methods (P02)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ssl_methods import label_propagation, label_spreading, make_dataset, self_training_logreg, supervised_knn


def stats(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def sample_labeled_mask(y: np.ndarray, frac: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    y_obs = np.full_like(y, -1)
    for c in (0, 1):
        idx = np.nonzero(y == c)[0]
        k = max(2, int(round(len(idx) * frac)))
        chosen = rng.choice(idx, size=k, replace=False)
        y_obs[chosen] = c
    return y_obs


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    methods = [
        ("Label Prop", label_propagation, "#2563eb"),
        ("Label Spreading", label_spreading, "#16a34a"),
        ("Self-Training", self_training_logreg, "#ea580c"),
        ("Supervised k-NN", supervised_knn, "#64748b"),
    ]
    regimes = ["moons", "circles", "blobs"]
    fracs = [0.02, 0.05, 0.10, 0.20]

    reg_acc = {r: {} for r in regimes}
    reg_ms = {m: [] for m, _, _ in methods}
    for r in regimes:
        for name, fn, _ in methods:
            accs = []
            for s in range(12):
                X, y = make_dataset(r, n=240, seed=s)
                y_obs = sample_labeled_mask(y, 0.05, seed=s + 99)
                unlab = y_obs < 0
                t0 = time.perf_counter()
                pred = fn(X, y_obs)
                if r == "moons":
                    reg_ms[name].append((time.perf_counter() - t0) * 1000.0)
                accs.append(float(np.mean(pred[unlab] == y[unlab])))
            reg_acc[r][name] = stats(accs)

    frac_acc = {name: {"med": [], "p25": [], "p75": []} for name, _, _ in methods}
    for frac in fracs:
        for name, fn, _ in methods:
            accs = []
            for s in range(12):
                X, y = make_dataset("moons", n=240, seed=200 + s)
                y_obs = sample_labeled_mask(y, frac, seed=300 + s)
                unlab = y_obs < 0
                pred = fn(X, y_obs)
                accs.append(float(np.mean(pred[unlab] == y[unlab])))
            st = stats(accs)
            for k in ("med", "p25", "p75"):
                frac_acc[name][k].append(st[k])

    ms_summary = {m: stats(reg_ms[m]) for m, _, _ in methods}
    (out_dir / "ssl_metrics.json").write_text(json.dumps({
        "reg_acc_5pct": reg_acc, "fracs": fracs, "frac_acc_moons": frac_acc, "ms_moons": ms_summary
    }, indent=2))

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8))
    fig.suptitle("Semi-Supervised Learning: Label Propagation vs Label Spreading vs Self-Training vs k-NN (g22b P02)", fontsize=12, fontweight="bold", y=0.98)

    ax = axes[0]
    x = np.arange(len(regimes))
    w = 0.19
    for i, (name, _, col) in enumerate(methods):
        meds = [reg_acc[r][name]["med"] for r in regimes]
        lo = [reg_acc[r][name]["med"] - reg_acc[r][name]["p25"] for r in regimes]
        hi = [reg_acc[r][name]["p75"] - reg_acc[r][name]["med"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, meds, width=w, color=col, label=name, zorder=3)
        ax.errorbar(x + (i - 1.5) * w, meds, yerr=[lo, hi], fmt="none", ecolor="#0f172a", capsize=2.5, lw=1.0, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(["Two Moons", "Concentric Circles", "Gaussian Blobs"])
    ax.set_ylim(0.45, 1.04)
    ax.set_ylabel("Unlabeled Accuracy (5% Labeled, IQR)")
    ax.set_title("A. Manifold vs Linear Regimes (12 seeds)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    for name, _, col in methods:
        ax.plot([f * 100 for f in fracs], frac_acc[name]["med"], "o-", color=col, lw=2.0, label=name)
        ax.fill_between([f * 100 for f in fracs], frac_acc[name]["p25"], frac_acc[name]["p75"], color=col, alpha=0.14)
    ax.set_xlabel("Labeled Fraction (%)")
    ax.set_ylabel("Unlabeled Accuracy (IQR)")
    ax.set_title("B. Label Efficiency Curve (Two Moons)", fontweight="bold")
    ax.grid(alpha=0.25)

    ax = axes[2]
    ys = np.arange(len(methods))
    for yi, (name, _, col) in enumerate(methods):
        st = ms_summary[name]
        ax.errorbar(st["med"], yi, xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]], fmt="o", markersize=8, color=col, ecolor="#0f172a", capsize=4, lw=1.5)
        ax.text(st["p75"] * 1.15, yi, f"{st['med']:.2f} ms", va="center", fontsize=8.5, fontweight="bold")
    ax.set_xscale("log")
    ax.set_yticks(ys)
    ax.set_yticklabels([m for m, _, _ in methods])
    ax.set_xlim(0.05, max(ms_summary[m]["p75"] for m, _, _ in methods) * 5.0)
    ax.set_xlabel("Runtime (ms, Log, IQR)")
    ax.set_title("C. Runtime on Two Moons (N=240)", fontweight="bold")
    ax.grid(True, which="both", axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.01), fontsize=9.2, frameon=True)
    fig.tight_layout(rect=[0, 0.08, 1, 0.93])
    fig.savefig(out_dir / "ssl_benchmark.png", dpi=150)
    plt.close(fig)
    print("P02 V1 complete")


if __name__ == "__main__":
    main()
