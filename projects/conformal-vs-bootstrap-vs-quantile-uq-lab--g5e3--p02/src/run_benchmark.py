"""Benchmark Split Conformal vs CQR vs Residual Bootstrap across 3 data regimes."""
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
    ConformalizedQuantileRegressor,
    ResidualBootstrapRegressor,
    evaluate_intervals,
)

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def make_data(regime: str, n: int, rng: np.random.Generator, is_test: bool = False):
    if regime == "covariate_shift" and is_test:
        x = rng.normal(1.2, 1.0, size=n)
    else:
        x = rng.uniform(-2.0, 2.0, size=n)
    signal = np.sin(1.2 * x) + 0.35 * x
    if regime == "homoscedastic":
        noise = rng.normal(0.0, 0.45, size=n)
    elif regime == "heteroscedastic":
        noise = rng.normal(0.0, 0.15 + 0.75 * np.abs(x), size=n)
    else:
        noise = rng.normal(0.0, 0.2 + 0.6 * np.abs(x), size=n)
    return x, signal + noise


def run():
    alpha = 0.10
    regimes = ["homoscedastic", "heteroscedastic", "covariate_shift"]
    methods = ["SplitConformal", "CQR", "ResidualBootstrap"]
    rows = []
    for regime in regimes:
        agg = {m: {"mc": [], "ws": [], "w": []} for m in methods}
        for seed in range(5):
            rng = np.random.default_rng(100 + seed)
            x_tr, y_tr = make_data(regime, 400, rng, False)
            x_cal, y_cal = make_data(regime, 300, rng, False)
            x_te, y_te = make_data(regime, 800, rng, True)

            sc = SplitConformalRegressor(degree=3).fit_calibrate(x_tr, y_tr, x_cal, y_cal, alpha)
            cqr = ConformalizedQuantileRegressor(degree=3).fit_calibrate(x_tr, y_tr, x_cal, y_cal, alpha)
            rb = ResidualBootstrapRegressor(degree=3).fit(np.concatenate([x_tr, x_cal]), np.concatenate([y_tr, y_cal]), alpha)

            for name, model in [("SplitConformal", sc), ("CQR", cqr), ("ResidualBootstrap", rb)]:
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
                "worst_slice_cov_mean": round(float(np.mean(agg[m]["ws"])), 4),
                "mean_width": round(float(np.mean(agg[m]["w"])), 4),
            })

    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "metrics.json").write_text(json.dumps({"alpha": alpha, "target_coverage": 0.9, "rows": rows}, indent=2), encoding="utf-8")

    # 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=150)
    x_pos = np.arange(len(regimes))
    bw = 0.25
    colors = {"SplitConformal": "#2563eb", "CQR": "#16a34a", "ResidualBootstrap": "#ea580c"}
    labels = ["Homoscedastic", "Heteroscedastic", "Covariate\nShift"]

    for i, m in enumerate(methods):
        mc = [r["marginal_cov_mean"] * 100 for r in rows if r["method"] == m]
        ws = [r["worst_slice_cov_mean"] * 100 for r in rows if r["method"] == m]
        wd = [r["mean_width"] for r in rows if r["method"] == m]
        axes[0].bar(x_pos + (i - 1) * bw, mc, bw, color=colors[m], label=m)
        axes[1].bar(x_pos + (i - 1) * bw, ws, bw, color=colors[m], label=m)
        axes[2].bar(x_pos + (i - 1) * bw, wd, bw, color=colors[m], label=m)

    axes[0].axhline(90.0, color="#dc2626", ls="--", lw=1.2, label="90% target")
    axes[0].set_title("Marginal Coverage (%)")
    axes[0].set_ylim(55, 100)
    axes[1].axhline(90.0, color="#dc2626", ls="--", lw=1.2)
    axes[1].set_title("Worst-Slice Conditional Coverage (%)")
    axes[1].set_ylim(40, 100)
    axes[2].set_title("Mean Prediction Interval Width")
    for ax in axes:
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels)
        ax.grid(True, axis="y", alpha=0.3)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.94))
    fig.suptitle("Uncertainty Quantification: Split Conformal vs CQR vs Residual Bootstrap (5 Seeds)", fontsize=12, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(OUT / "conformal_uq_bench.png")
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    run()
