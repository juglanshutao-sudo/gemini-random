"""Run P04 post-hoc calibration benchmark and render 3-panel chart."""
from __future__ import annotations
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from calibration import (
    sigmoid, binary_nll, brier_score, expected_calibration_error,
    fit_temperature, fit_platt, fit_isotonic_pava, predict_isotonic,
    generate_calibration_data,
)

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def eval_all(logits_cal, y_cal, logits_test, y_test):
    T = fit_temperature(logits_cal, y_cal)
    a, b = fit_platt(logits_cal, y_cal)
    kx, ky = fit_isotonic_pava(sigmoid(logits_cal), y_cal)
    preds = {
        "Uncalibrated": sigmoid(logits_test),
        "Temp-Scaling": sigmoid(logits_test / T),
        "Platt-Scaling": sigmoid(a * logits_test + b),
        "Isotonic-PAVA": predict_isotonic(kx, ky, sigmoid(logits_test)),
    }
    return {
        m: {
            "ece": expected_calibration_error(p, y_test, n_bins=15),
            "brier": brier_score(p, y_test),
            "nll": binary_nll(p, y_test),
            "probs": p,
        }
        for m, p in preds.items()
    }


def main():
    regimes = ["overconfident_id", "shifted_bias", "nonlinear_skew"]
    methods = ["Uncalibrated", "Temp-Scaling", "Platt-Scaling", "Isotonic-PAVA"]
    seeds = list(range(10))

    regime_records = []
    for reg in regimes:
        per_m = {m: [] for m in methods}
        for s in seeds:
            lc, yc, lt, yt = generate_calibration_data(reg, n_cal=500, n_test=2000, seed=s)
            res = eval_all(lc, yc, lt, yt)
            for m in methods:
                per_m[m].append(res[m])
        for m in methods:
            regime_records.append({
                "regime": reg,
                "method": m,
                "ece_mean": float(np.mean([x["ece"] for x in per_m[m]])),
                "ece_std": float(np.std([x["ece"] for x in per_m[m]])),
                "brier_mean": float(np.mean([x["brier"] for x in per_m[m]])),
                "nll_mean": float(np.mean([x["nll"] for x in per_m[m]])),
            })

    # Sample-size ablation on nonlinear_skew
    n_cals = [50, 150, 500, 1500]
    ablation = []
    for nc in n_cals:
        per_m = {m: [] for m in methods}
        for s in seeds:
            lc, yc, lt, yt = generate_calibration_data("nonlinear_skew", n_cal=nc, n_test=2000, seed=s)
            res = eval_all(lc, yc, lt, yt)
            for m in methods:
                per_m[m].append(res[m]["ece"])
        for m in methods:
            ablation.append({
                "n_cal": nc,
                "method": m,
                "ece_mean": float(np.mean(per_m[m])),
                "ece_std": float(np.std(per_m[m])),
            })

    out = {"regimes": regime_records, "ablation": ablation}
    (RESULTS_DIR / "calibration_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # Reliability diagram data on shifted_bias seed 0
    lc, yc, lt, yt = generate_calibration_data("shifted_bias", n_cal=500, n_test=4000, seed=0)
    rel_res = eval_all(lc, yc, lt, yt)

    colors = {"Uncalibrated": "#e63946", "Temp-Scaling": "#f4a261", "Platt-Scaling": "#3a86ff", "Isotonic-PAVA": "#2a9d8f"}
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("Post-Hoc Probability Calibration Lab (10 Seeds, Held-Out N_test=2000)", fontsize=13.5, fontweight="bold", y=0.99)

    # Panel 1: ECE across 3 regimes (N_cal=500)
    ax = axes[0]
    x = np.arange(len(regimes))
    w = 0.19
    for idx_m, m in enumerate(methods):
        sub = [r for r in regime_records if r["method"] == m]
        vals = [r["ece_mean"] for r in sub]
        sds = [r["ece_std"] for r in sub]
        ax.bar(x + (idx_m - 1.5) * w, vals, w, yerr=sds, capsize=2.5, color=colors[m], label=m)
    ax.set_title("15-Bin ECE Across Regimes (N_cal=500)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(["Overconfident\nID", "Shifted\nBias", "Nonlinear\nSkew"])
    ax.set_ylabel("Expected Calibration Error (lower is better)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2)

    # Panel 2: Sample-size ablation (nonlinear_skew)
    ax = axes[1]
    for m in methods:
        sub = [r for r in ablation if r["method"] == m]
        xs = [r["n_cal"] for r in sub]
        ys = [r["ece_mean"] for r in sub]
        sd = [r["ece_std"] for r in sub]
        ax.plot(xs, ys, marker="o", lw=2.1, color=colors[m], label=m)
        ax.fill_between(xs, np.array(ys) - np.array(sd), np.array(ys) + np.array(sd), color=colors[m], alpha=0.14)
    ax.set_xscale("log")
    ax.set_xticks(n_cals); ax.set_xticklabels([str(n) for n in n_cals])
    ax.set_title("Calibration Set Size Ablation\n(Nonlinear Skew Regime)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Calibration Samples N_cal (log)")
    ax.set_ylabel("Held-Out ECE")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2)

    # Panel 3: Reliability diagram on shifted_bias
    ax = axes[2]
    ax.plot([0, 1], [0, 1], "k--", lw=1.2, label="Perfect")
    edges = np.linspace(0, 1, 11)
    for m in methods:
        p = rel_res[m]["probs"]
        bx, by = [], []
        for b in range(10):
            mask = (p >= edges[b]) & (p <= edges[b + 1] if b == 9 else p < edges[b + 1])
            if np.sum(mask) >= 15:
                bx.append(float(np.mean(p[mask])))
                by.append(float(np.mean(yt[mask])))
        ax.plot(bx, by, marker="o", lw=2.0, color=colors[m], label=m)
    ax.set_title("Reliability Diagram (Shifted Bias Regime)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Mean Predicted Probability")
    ax.set_ylabel("Empirical Positive Rate")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=True, fontsize=8.2, loc="upper left")

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "calibration_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P04 V1 benchmark")
    for r in regime_records:
        print(f"  [{r['regime']:16s}] {r['method']:13s} ECE={r['ece_mean']:.4f} Brier={r['brier_mean']:.4f} NLL={r['nll_mean']:.4f}")


if __name__ == "__main__":
    main()
