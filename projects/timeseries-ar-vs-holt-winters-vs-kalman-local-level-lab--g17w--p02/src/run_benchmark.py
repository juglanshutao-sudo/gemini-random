"""Batch 17 P02 V2 Benchmark: True Rolling-Origin CV Time-Series Forecasting."""
from __future__ import annotations

import gc
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedFormatter, FixedLocator

from ts_forecasters import (
    forecast_ar_ols,
    forecast_holt_winters_additive,
    forecast_kalman_local_trend,
    forecast_seasonal_naive,
    make_ts_regime,
    mase,
    smape,
)

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def run_benchmark() -> None:
    n_total = 156
    horizon = 24
    period = 12
    origins = [84, 96, 108, 120, 132]  # 5 rolling origins
    seeds = list(range(1, 13))         # 12 seeds -> 60 rolling-origin folds per regime
    regimes = ["linear_trend", "additive_seasonal", "ar_damped", "level_shift_break"]
    models = {
        "Seasonal Naive": lambda y: forecast_seasonal_naive(y, horizon, period),
        "AR(12) OLS": lambda y: forecast_ar_ols(y, horizon, p=12),
        "Holt-Winters (Tuned)": lambda y: forecast_holt_winters_additive(y, horizon, period),
        "Kalman Local-Trend (No Season)": lambda y: forecast_kalman_local_trend(y, horizon),
    }

    # Warmup
    yw = make_ts_regime(120, "additive_seasonal", 0, period)
    for fn in models.values():
        fn(yw[:96])

    results = {}
    for reg in regimes:
        per_m = {m: {"mase": [], "smape": [], "ms": []} for m in models}
        for seed in seeds:
            y = make_ts_regime(n_total, reg, seed, period)
            for orig in origins:
                y_tr, y_te = y[:orig], y[orig : orig + horizon]
                for name, fn in models.items():
                    gc.disable()
                    t0 = time.perf_counter()
                    pred = fn(y_tr)
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    gc.enable()
                    per_m[name]["mase"].append(mase(y_tr, y_te, pred, period))
                    per_m[name]["smape"].append(smape(y_te, pred))
                    per_m[name]["ms"].append(dt_ms)
        results[reg] = {}
        for name in models:
            ma = np.array(per_m[name]["mase"])
            sa = np.array(per_m[name]["smape"])
            ta = np.array(per_m[name]["ms"])
            results[reg][name] = {
                "mase_median": float(np.median(ma)),
                "mase_p25": float(np.percentile(ma, 25)),
                "mase_p75": float(np.percentile(ma, 75)),
                "smape_median": float(np.median(sa)),
                "smape_p25": float(np.percentile(sa, 25)),
                "smape_p75": float(np.percentile(sa, 75)),
                "runtime_median_ms": float(np.median(ta)),
                "runtime_p25_ms": float(np.percentile(ta, 25)),
                "runtime_p75_ms": float(np.percentile(ta, 75)),
            }

    payload = {
        "n_total": n_total,
        "origins": origins,
        "horizon": horizon,
        "period": period,
        "seeds": len(seeds),
        "total_folds_per_regime": len(seeds) * len(origins),
        "regimes": results,
    }
    (RESULTS_DIR / "ts_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # V2 Chart: Grouped dot-and-whisker (NO connecting lines across unordered categorical regimes)
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.4), dpi=160)
    colors = {
        "Seasonal Naive": "#6b7280",
        "AR(12) OLS": "#2563eb",
        "Holt-Winters (Tuned)": "#16a34a",
        "Kalman Local-Trend (No Season)": "#ea580c",
    }
    markers = {
        "Seasonal Naive": "^",
        "AR(12) OLS": "o",
        "Holt-Winters (Tuned)": "s",
        "Kalman Local-Trend (No Season)": "D",
    }
    x = np.arange(len(regimes))
    reg_labels = ["Linear\nTrend", "Additive\nSeasonal", "AR(2)\nDamped", "Level-Shift\nBreak"]
    offsets = np.linspace(-0.24, 0.24, len(models))

    panel_specs = [
        (axes[0], "mase_median", "mase_p25", "mase_p75", "MASE (log, lower better)", "A. Rolling-Origin MASE (Median & IQR)", [0.2, 0.5, 1.0, 2.0, 5.0]),
        (axes[1], "smape_median", "smape_p25", "smape_p75", "sMAPE % (log, lower better)", "B. Rolling-Origin sMAPE % (Median & IQR)", [1, 2, 5, 10, 25]),
        (axes[2], "runtime_median_ms", "runtime_p25_ms", "runtime_p75_ms", "Fit + 24-Step Forecast (ms, log)", "C. Single-Thread Runtime (Median & IQR)", [0.005, 0.02, 0.1, 0.5, 2.0]),
    ]

    handles = []
    for p_idx, (ax, mk, pk25, pk75, ylabel, title, ticks) in enumerate(panel_specs):
        for m_idx, name in enumerate(models):
            med = np.array([results[r][name][mk] for r in regimes])
            p25 = np.array([results[r][name][pk25] for r in regimes])
            p75 = np.array([results[r][name][pk75] for r in regimes])
            yerr = np.vstack([np.maximum(med - p25, 0.0), np.maximum(p75 - med, 0.0)])
            h = ax.errorbar(
                x + offsets[m_idx], med, yerr=yerr, fmt=markers[name], color=colors[name],
                capsize=3, markersize=6.5, elinewidth=1.4, label=name
            )
            if p_idx == 0:
                handles.append(h)
        for xv in (0.5, 1.5, 2.5):
            ax.axvline(xv, color="#e5e7eb", linewidth=1.0, zorder=0)
        if p_idx == 0:
            ax.axhline(1.0, color="#9ca3af", linestyle="--", linewidth=1.0)
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(FixedFormatter([str(t) for t in ticks]))
        ax.set_xticks(x)
        ax.set_xticklabels(reg_labels, fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(True, which="major", axis="y", alpha=0.25)

    fig.suptitle(
        f"Batch 17 P02 V2 — True Rolling-Origin Forecasting ({len(origins)} origins x {len(seeds)} seeds = {len(origins)*len(seeds)} folds, H={horizon}, P={period})",
        fontsize=11.5, fontweight="bold", y=0.98
    )
    fig.legend(
        handles, list(models.keys()), loc="lower center", ncol=4, fontsize=8.5,
        frameon=True, bbox_to_anchor=(0.5, 0.01)
    )
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(RESULTS_DIR / "ts_benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
