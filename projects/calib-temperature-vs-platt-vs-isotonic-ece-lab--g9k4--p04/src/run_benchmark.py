"""Run P04 V2 post-hoc calibration benchmark (fixed test set in ablation, ddof=1, Laplace PAVA)."""
from __future__ import annotations
import json, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from calibration import (
    sigmoid, binary_nll, brier_score, expected_calibration_error, adaptive_ece,
    fit_temperature, fit_platt, fit_isotonic_pava, predict_isotonic, generate_split_data,
)

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def eval_all(lc, yc, lt, yt):
    T = fit_temperature(lc, yc)
    a, b = fit_platt(lc, yc)
    kx, ky = fit_isotonic_pava(sigmoid(lc), yc, laplace_alpha=0.5)
    preds = {
        "Uncalibrated": sigmoid(lt),
        "Temp-Scaling": sigmoid(lt / T),
        "Platt-Scaling": sigmoid(a * lt + b),
        "Isotonic-PAVA": predict_isotonic(kx, ky, sigmoid(lt)),
    }
    return {
        m: {
            "ece": expected_calibration_error(p, yt, n_bins=15),
            "aece": adaptive_ece(p, yt, n_bins=15),
            "brier": brier_score(p, yt),
            "nll": binary_nll(p, yt),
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
            lc, yc, lt, yt = generate_split_data(reg, n_cal=500, n_test=2000, cal_seed=s, test_seed=1000 + s)
            res = eval_all(lc, yc, lt, yt)
            for m in methods:
                per_m[m].append(res[m])
        for m in methods:
            regime_records.append({
                "regime": reg,
                "method": m,
                "ece_mean": float(np.mean([x["ece"] for x in per_m[m]])),
                "ece_std": float(np.std([x["ece"] for x in per_m[m]], ddof=1)),
                "aece_mean": float(np.mean([x["aece"] for x in per_m[m]])),
                "brier_mean": float(np.mean([x["brier"] for x in per_m[m]])),
                "nll_mean": float(np.mean([x["nll"] for x in per_m[m]])),
                "nll_std": float(np.std([x["nll"] for x in per_m[m]], ddof=1)),
            })

    # Fixed held-out test set per seed across all n_cal values
    n_cals = [50, 150, 500, 1500]
    ablation = []
    for nc in n_cals:
        per_m = {m: [] for m in methods}
        for s in seeds:
            lc, yc, lt, yt = generate_split_data("nonlinear_skew", n_cal=nc, n_test=2000, cal_seed=s, test_seed=5000 + s)
            res = eval_all(lc, yc, lt, yt)
            for m in methods:
                per_m[m].append(res[m])
        for m in methods:
            ablation.append({
                "n_cal": nc,
                "method": m,
                "ece_mean": float(np.mean([x["ece"] for x in per_m[m]])),
                "ece_std": float(np.std([x["ece"] for x in per_m[m]], ddof=1)),
                "nll_mean": float(np.mean([x["nll"] for x in per_m[m]])),
                "brier_mean": float(np.mean([x["brier"] for x in per_m[m]])),
            })

    out = {"regimes": regime_records, "ablation": ablation}
    (RESULTS_DIR / "calibration_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # Reliability diagram (aligned N_test=2000, N_cal=500)
    lc, yc, lt, yt = generate_split_data("shifted_bias", n_cal=500, n_test=2000, cal_seed=0, test_seed=1000)
    rel_res = eval_all(lc, yc, lt, yt)

    colors = {"Uncalibrated": "#e63946", "Temp-Scaling": "#f4a261", "Platt-Scaling": "#3a86ff", "Isotonic-PAVA": "#2a9d8f"}
    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.3), dpi=160)
    fig.suptitle("Post-Hoc Calibration Lab: Laplace-Smoothed PAVA vs Platt vs Temp (10 Seeds, N_test=2000)", fontsize=13.0, fontweight="bold", y=0.99)

    ax = axes[0]
    x = np.arange(len(regimes)); w = 0.19
    for idx_m, m in enumerate(methods):
        sub = [r for r in regime_records if r["method"] == m]
        ax.bar(x + (idx_m - 1.5) * w, [r["ece_mean"] for r in sub], w, yerr=[r["ece_std"] for r in sub], capsize=2.5, color=colors[m], label=m)
    ax.set_title("15-Bin ECE Across Regimes (N_cal=500)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(["Overconfident\nID", "Shifted\nBias", "Nonlinear\nSkew"])
    ax.set_ylabel("Expected Calibration Error"); ax.grid(True, axis="y", alpha=0.25); ax.legend(frameon=True, fontsize=8.2)

    ax = axes[1]
    for m in methods:
        sub = [r for r in ablation if r["method"] == m]
        xs = [r["n_cal"] for r in sub]
        ys = np.array([r["ece_mean"] for r in sub])
        sd = np.array([r["ece_std"] for r in sub])
        ax.plot(xs, ys, marker="o", lw=2.1, color=colors[m], label=m)
        ax.fill_between(xs, np.clip(ys - sd, 0, None), ys + sd, color=colors[m], alpha=0.14)
    ax.set_xscale("log"); ax.set_xticks(n_cals); ax.set_xticklabels([str(n) for n in n_cals])
    ax.set_title("Fixed-Test Sample-Size Ablation\n(Nonlinear Skew Regime)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Calibration Samples N_cal (log)"); ax.set_ylabel("Held-Out ECE")
    ax.grid(True, which="both", alpha=0.25); ax.legend(frameon=True, fontsize=8.2)

    ax = axes[2]
    ax.plot([0, 1], [0, 1], "k--", lw=1.2, label="Perfect")
    edges = np.linspace(0, 1, 11)
    for m in methods:
        p = rel_res[m]["probs"]
        bx, by = [], []
        for b in range(10):
            mask = (p >= edges[b]) & (p <= edges[b + 1] if b == 9 else p < edges[b + 1])
            if np.sum(mask) >= 10:
                bx.append(float(np.mean(p[mask]))); by.append(float(np.mean(yt[mask])))
        ax.plot(bx, by, marker="o", lw=2.0, color=colors[m], label=m)
    ax.set_title("Reliability Diagram (Shifted Bias, N_cal=500)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Mean Predicted Probability"); ax.set_ylabel("Empirical Positive Rate")
    ax.grid(True, alpha=0.25); ax.legend(frameon=True, fontsize=8.2, loc="upper left")

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "calibration_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P04 V2 benchmark")
    for r in regime_records:
        print(f"  [{r['regime']:16s}] {r['method']:13s} ECE={r['ece_mean']:.4f} aECE={r['aece_mean']:.4f} Brier={r['brier_mean']:.4f} NLL={r['nll_mean']:.4f}")


if __name__ == "__main__":
    main()
