"""V2 10-seed benchmark with true Residual Bootstrap & Weighted Conformal on in-support covariate shift."""
from __future__ import annotations
import csv
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from conformal_uq import (
    SplitConformalRegressor,
    WeightedConformalRegressor,
    ConformalizedQuantileRegressor,
    ResidualBootstrapRegressor,
    evaluate_intervals,
)

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def _tilt_weight(x: np.ndarray) -> np.ndarray:
    # Exact density ratio for Beta(3, 1.2) mapped to [-2, 2] vs Uniform(-2, 2)
    u = np.clip((x + 2.0) / 4.0, 1e-4, 1.0 - 1e-4)
    return (u ** 2.0) * ((1.0 - u) ** 0.2)


def make_data(regime: str, n: int, rng: np.random.Generator, is_test: bool = False):
    if regime not in ("homoscedastic", "heteroscedastic", "covariate_shift"):
        raise ValueError(f"unknown regime: {regime}")
    if regime == "covariate_shift" and is_test:
        # In-support tilted distribution on [-2, 2] (high density near +2 where noise is largest)
        x = -2.0 + 4.0 * rng.beta(3.0, 1.2, size=n)
    else:
        x = rng.uniform(-2.0, 2.0, size=n)
    signal = np.sin(1.2 * x) + 0.35 * x
    if regime == "homoscedastic":
        noise = rng.normal(0.0, 0.45, size=n)
    else:
        noise = rng.normal(0.0, 0.15 + 0.75 * np.abs(x), size=n)
    return x, signal + noise


def run():
    alpha = 0.10
    n_seeds = 10
    regimes = ["homoscedastic", "heteroscedastic", "covariate_shift"]
    methods = ["SplitConformal", "WeightedConformal", "CQR", "ResidualBootstrap"]
    rows = []
    for regime in regimes:
        agg = {m: {"mc": [], "ws": [], "w": []} for m in methods}
        for seed in range(n_seeds):
            rng = np.random.default_rng(100 + seed)
            x_tr, y_tr = make_data(regime, 400, rng, False)
            x_cal, y_cal = make_data(regime, 300, rng, False)
            x_te, y_te = make_data(regime, 800, rng, True)

            wfn = _tilt_weight if regime == "covariate_shift" else (lambda z: np.ones_like(z))
            models = {
                "SplitConformal": SplitConformalRegressor(3).fit_calibrate(x_tr, y_tr, x_cal, y_cal, alpha),
                "WeightedConformal": WeightedConformalRegressor(wfn, 3).fit_calibrate(x_tr, y_tr, x_cal, y_cal, alpha),
                "CQR": ConformalizedQuantileRegressor(3).fit_calibrate(x_tr, y_tr, x_cal, y_cal, alpha),
                "ResidualBootstrap": ResidualBootstrapRegressor(3, n_boot=60, seed=seed).fit(x_tr, y_tr, alpha),
            }
            for name, model in models.items():
                lo, hi = model.predict_interval(x_te)
                res = evaluate_intervals(x_te, y_te, lo, hi)
                agg[name]["mc"].append(res["marginal_coverage"])
                agg[name]["ws"].append(res["worst_slice_coverage"])
                agg[name]["w"].append(res["mean_width"])

        for m in methods:
            rows.append({
                "regime": regime,
                "method": m,
                "marginal_cov_mean": round(float(np.mean(agg[m]["mc"])), 4),
                "marginal_cov_sd": round(float(np.std(agg[m]["mc"])), 4),
                "worst_slice_cov_mean": round(float(np.mean(agg[m]["ws"])), 4),
                "worst_slice_cov_sd": round(float(np.std(agg[m]["ws"])), 4),
                "mean_width": round(float(np.mean(agg[m]["w"])), 4),
                "width_sd": round(float(np.std(agg[m]["w"])), 4),
            })

    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "metrics.json").write_text(
        json.dumps({"alpha": alpha, "n_seeds": n_seeds, "n_tr": 400, "n_cal": 300, "n_te": 800, "rows": rows}, indent=2),
        encoding="utf-8",
    )

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    x_pos = np.arange(len(regimes))
    offsets = [-0.24, -0.08, 0.08, 0.24]
    colors = {"SplitConformal": "#2563eb", "WeightedConformal": "#7c3aed", "CQR": "#16a34a", "ResidualBootstrap": "#ea580c"}
    markers = {"SplitConformal": "o", "WeightedConformal": "D", "CQR": "s", "ResidualBootstrap": "^"}
    labels = ["Homoscedastic", "Heteroscedastic", "In-Support\nCovariate Shift"]

    for off, m in zip(offsets, methods):
        mc = [r["marginal_cov_mean"] * 100 for r in rows if r["method"] == m]
        mc_sd = [r["marginal_cov_sd"] * 100 for r in rows if r["method"] == m]
        ws = [r["worst_slice_cov_mean"] * 100 for r in rows if r["method"] == m]
        ws_sd = [r["worst_slice_cov_sd"] * 100 for r in rows if r["method"] == m]
        wd = [r["mean_width"] for r in rows if r["method"] == m]
        wd_sd = [r["width_sd"] for r in rows if r["method"] == m]
        axes[0].errorbar(x_pos + off, mc, yerr=mc_sd, fmt=markers[m], capsize=3, color=colors[m], label=m)
        axes[1].errorbar(x_pos + off, ws, yerr=ws_sd, fmt=markers[m], capsize=3, color=colors[m])
        axes[2].errorbar(x_pos + off, wd, yerr=wd_sd, fmt=markers[m], capsize=3, color=colors[m])

    axes[0].axhline(90.0, color="#dc2626", ls="--", lw=1.2, label="90% target")
    axes[0].set_title("Marginal Coverage (%, ±1 SD)")
    axes[1].axhline(90.0, color="#dc2626", ls="--", lw=1.2)
    axes[1].set_title("Worst-Slice Coverage (%, ±1 SD)")
    axes[2].set_title("Mean Interval Width (±1 SD)")
    for ax in axes:
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels)
        ax.grid(True, axis="y", alpha=0.3)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("Uncertainty Quantification V2: Conformal vs Weighted Conformal vs CQR vs Bootstrap (10 Seeds)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT / "conformal_uq_bench.png")
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    run()
