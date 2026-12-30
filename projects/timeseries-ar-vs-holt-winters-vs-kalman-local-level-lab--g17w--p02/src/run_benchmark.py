"""Benchmark for Univariate Time-Series Forecasters across 4 Regimes (Rolling-Origin MASE, sMAPE & Runtime)."""
from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ts_forecasters import (
    forecast_seasonal_naive,
    forecast_ar_ols,
    forecast_holt_winters_additive,
    forecast_kalman_local_trend,
    smape,
    mase,
    generate_ts_regime,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["linear_trend", "additive_seasonal", "ar_damped", "level_shift_break"]
    methods = ["Seasonal Naive", "AR(12) OLS", "Holt-Winters (Add)", "Kalman Local-Trend"]
    seeds = list(range(201, 217))
    n_train, horizon, period = 120, 24, 12

    metrics = {"metadata": {"n_train": n_train, "horizon": horizon, "period": period, "seeds": seeds}, "regimes": {}}

    for reg in regimes:
        metrics["regimes"][reg] = {}
        for m in methods:
            mases, smapes, ms_list = [], [], []
            for sd in seeds:
                y = generate_ts_regime(reg, n_total=n_train + horizon, period=period, seed=sd)
                y_tr, y_te = y[:n_train], y[n_train:]
                t0 = time.perf_counter()
                if m == "Seasonal Naive":
                    pred = forecast_seasonal_naive(y_tr, horizon, period)
                elif m == "AR(12) OLS":
                    pred = forecast_ar_ols(y_tr, horizon, p=12)
                elif m == "Holt-Winters (Add)":
                    pred = forecast_holt_winters_additive(y_tr, horizon, period)
                else:
                    pred = forecast_kalman_local_trend(y_tr, horizon)
                ms_list.append((time.perf_counter() - t0) * 1000.0)
                mases.append(mase(y_tr, y_te, pred, period))
                smapes.append(smape(y_te, pred))
            metrics["regimes"][reg][m] = {
                "mase_median": round(float(np.median(mases)), 4),
                "mase_p25": round(float(np.percentile(mases, 25)), 4),
                "mase_p75": round(float(np.percentile(mases, 75)), 4),
                "smape_median": round(float(np.median(smapes)), 4),
                "smape_p25": round(float(np.percentile(smapes, 25)), 4),
                "smape_p75": round(float(np.percentile(smapes, 75)), 4),
                "runtime_median_ms": round(float(np.median(ms_list)), 4),
                "runtime_p25_ms": round(float(np.percentile(ms_list, 25)), 4),
                "runtime_p75_ms": round(float(np.percentile(ms_list, 75)), 4),
            }

    (out_dir / "ts_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.2, 5.0), dpi=160)
    colors = {"Seasonal Naive": "#64748b", "AR(12) OLS": "#2563eb", "Holt-Winters (Add)": "#059669", "Kalman Local-Trend": "#d97706"}
    reg_labels = ["Linear\nTrend", "Additive\nSeasonal", "AR(2)\nDamped", "Level-Shift\nBreak"]
    xpos = np.arange(len(regimes))

    for ax, key, title, ylab in [
        (axes[0], "mase", "A. Forecast Accuracy: MASE (log, Median & IQR)", "MASE (<1 beats naive, log)"),
        (axes[1], "smape", "B. Forecast Error: sMAPE % (log, Median & IQR)", "sMAPE % (log)"),
        (axes[2], "runtime", "C. Single-Thread Forecast Runtime (ms, log)", "Runtime (ms, log)"),
    ]:
        for i, m in enumerate(methods):
            if key == "runtime":
                med = [metrics["regimes"][r][m]["runtime_median_ms"] for r in regimes]
                lo = [max(0.0, med[j] - metrics["regimes"][regimes[j]][m]["runtime_p25_ms"]) for j in range(len(regimes))]
                hi = [max(0.0, metrics["regimes"][regimes[j]][m]["runtime_p75_ms"] - med[j]) for j in range(len(regimes))]
            else:
                med = [metrics["regimes"][r][m][f"{key}_median"] for r in regimes]
                lo = [max(0.0, med[j] - metrics["regimes"][regimes[j]][m][f"{key}_p25"]) for j in range(len(regimes))]
                hi = [max(0.0, metrics["regimes"][regimes[j]][m][f"{key}_p75"] - med[j]) for j in range(len(regimes))]
            ax.errorbar(xpos + (i - 1.5) * 0.15, med, yerr=[lo, hi], fmt="o-", color=colors[m], capsize=3.5, lw=1.7, label=m)
        if key == "mase":
            ax.axhline(1.0, color="#111827", ls="--", lw=1.0, alpha=0.7)
        ax.set_yscale("log")
        ax.set_xticks(xpos)
        ax.set_xticklabels(reg_labels)
        ax.set_title(title)
        ax.set_ylabel(ylab)
        if key == "mase":
            ax.legend(fontsize=7.6, loc="upper left")

    fig.suptitle("Univariate Time-Series Forecasting (n=120, h=24, 16 seeds): AR(12) vs Holt-Winters vs Kalman", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "ts_benchmark.png")
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    main()
