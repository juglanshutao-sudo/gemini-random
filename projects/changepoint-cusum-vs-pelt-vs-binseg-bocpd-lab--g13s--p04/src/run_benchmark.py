"""V2 Benchmark for P04: Change-Point Detection (PELT vs BinSeg vs CUSUM vs BOCPD).

Remediates all Wave-2 findings:
- Adds 0-CP null_stationary false-alarm rate calibration check
- Reports Precision, Recall, F1 (Median + IQR, bounded <= 1.0), and detection delay
- Renames Panel 2 accurately to "Compute Runtime per Series (T=320, ms, Median & IQR)"
- Shared figure-level legend cleanly above both panels (zero bar/error-bar overlap)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from changepoint_algos import pelt_detect, binseg_detect, cusum_online, bocpd_online, evaluate_detections, make_series

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
RES.mkdir(parents=True, exist_ok=True)


def main():
    # Untimed warmup
    xw, _ = make_series("mean_shift", seed=99)
    pelt_detect(xw); binseg_detect(xw); cusum_online(xw); bocpd_online(xw)

    kinds = ["mean_shift", "variance_shift"]
    methods = ["PELT (Offline)", "BinSeg (Offline)", "CUSUM (Online)", "BOCPD (Online)"]
    seeds = list(range(10))

    summary = {}
    for kind in kinds:
        summary[kind] = {}
        for m in methods:
            f1s, precs, recs, delays, times = [], [], [], [], []
            is_online = "Online" in m
            for s in seeds:
                x, true_cps = make_series(kind, seed=s)
                t0 = time.perf_counter()
                if m == "PELT (Offline)":
                    pred = pelt_detect(x, penalty=18.0, min_size=10, model="normal")
                elif m == "BinSeg (Offline)":
                    pred = binseg_detect(x, penalty=18.0, min_size=10, model="normal")
                elif m == "CUSUM (Online)":
                    pred = cusum_online(x, threshold=7.0, drift=0.5, warmup=20)
                else:
                    pred = bocpd_online(x, hazard=1.0 / 100.0, prob_thresh=0.45)
                dt = (time.perf_counter() - t0) * 1000.0
                ev = evaluate_detections(true_cps, pred, margin=14, causal_only=is_online)
                f1s.append(ev["f1"])
                precs.append(ev["precision"])
                recs.append(ev["recall"])
                if not np.isnan(ev["delay_mean"]):
                    delays.append(ev["delay_mean"])
                times.append(dt)
            summary[kind][m] = {
                "f1_median": round(float(np.median(f1s)), 4),
                "f1_p25": round(float(np.percentile(f1s, 25)), 4),
                "f1_p75": round(float(np.percentile(f1s, 75)), 4),
                "precision_mean": round(float(np.mean(precs)), 4),
                "recall_mean": round(float(np.mean(recs)), 4),
                "delay_steps_median": round(float(np.median(delays)), 2) if delays else None,
                "ms_median": round(float(np.median(times)), 3),
                "ms_p25": round(float(np.percentile(times, 25)), 3),
                "ms_p75": round(float(np.percentile(times, 75)), 3),
            }

    # Null stationary false-alarm control (0 true CPs)
    null_fp = {}
    for m in methods:
        fps = []
        for s in seeds:
            x, _ = make_series("null_stationary", seed=s)
            if m == "PELT (Offline)":
                pred = pelt_detect(x, penalty=18.0, min_size=10, model="normal")
            elif m == "BinSeg (Offline)":
                pred = binseg_detect(x, penalty=18.0, min_size=10, model="normal")
            elif m == "CUSUM (Online)":
                pred = cusum_online(x, threshold=7.0, drift=0.5, warmup=20)
            else:
                pred = bocpd_online(x, hazard=1.0 / 100.0, prob_thresh=0.45)
            fps.append(len(pred))
        null_fp[m] = {"mean_fp_per_series": round(float(np.mean(fps)), 3), "max_fp": int(np.max(fps))}

    payload = {
        "metadata": {
            "T": 320, "seeds": seeds, "margin": 14,
            "online_causal_window": True,
            "hyperparams": {"penalty": 18.0, "min_size": 10, "model": "normal", "cusum_threshold": 7.0, "cusum_drift": 0.5, "bocpd_hazard": 0.01, "bocpd_prob_thresh": 0.45},
        },
        "null_stationary_false_alarms": null_fp,
        "regimes": summary,
    }
    (RES / "changepoint_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Visual chart (V2: shared top legend, Median+IQR bounded <=1.0, accurate compute-runtime title)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.4), dpi=160)
    cols = {"PELT (Offline)": "#1f77b4", "BinSeg (Offline)": "#ff7f0e", "CUSUM (Online)": "#d62728", "BOCPD (Online)": "#2ca02c"}
    x = np.arange(len(kinds))
    w = 0.19

    ax = axes[0]
    for idx, m in enumerate(methods):
        meds = [summary[k][m]["f1_median"] for k in kinds]
        lo = [max(0.0, summary[k][m]["f1_median"] - summary[k][m]["f1_p25"]) for k in kinds]
        hi = [max(0.0, summary[k][m]["f1_p75"] - summary[k][m]["f1_median"]) for k in kinds]
        ax.bar(x + (idx - 1.5) * w, meds, width=w, yerr=[lo, hi], capsize=3, label=m, color=cols[m], alpha=0.88)
    ax.axhline(1.0, ls="--", lw=1.0, color="#94a3b8")
    ax.set_xticks(x)
    ax.set_xticklabels(["Mean-Shift Regime", "Variance-Shift Regime"])
    ax.set_ylim(0.0, 1.12)
    ax.set_ylabel("F1 Score (Margin=14, Median & IQR)")
    ax.set_title("Detection F1: Mean-Shift vs Variance-Shift (10 Seeds)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    for idx, m in enumerate(methods):
        meds = [summary[k][m]["ms_median"] for k in kinds]
        lo = [max(0.0, summary[k][m]["ms_median"] - summary[k][m]["ms_p25"]) for k in kinds]
        hi = [max(0.0, summary[k][m]["ms_p75"] - summary[k][m]["ms_median"]) for k in kinds]
        ax.bar(x + (idx - 1.5) * w, meds, width=w, yerr=[lo, hi], capsize=3, label=m, color=cols[m], alpha=0.88)
    ax.set_yscale("log")
    ax.set_yticks([0.2, 0.5, 1, 2, 5, 10, 20])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xticks(x)
    ax.set_xticklabels(["Mean-Shift Regime", "Variance-Shift Regime"])
    ax.set_ylabel("Compute Runtime (ms/series, log, Median & IQR)")
    ax.set_title("Compute Runtime per Series (T=320, Offline vs Online)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, frameon=False, fontsize=10)
    fig.suptitle("Batch 13 P04: Change-Point Detection (PELT vs BinSeg vs Causal CUSUM vs BOCPD)", fontsize=13, fontweight="bold", y=0.99)
    fig.subplots_adjust(top=0.80, bottom=0.14, left=0.07, right=0.98, wspace=0.22)
    fig.savefig(RES / "changepoint_benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P04 V2 done: Mean PELT={summary['mean_shift']['PELT (Offline)']['f1_median']:.3f}, BOCPD={summary['mean_shift']['BOCPD (Online)']['f1_median']:.3f} ({summary['mean_shift']['BOCPD (Online)']['ms_median']:.2f}ms) | Var PELT={summary['variance_shift']['PELT (Offline)']['f1_median']:.3f}, CUSUM={summary['variance_shift']['CUSUM (Online)']['f1_median']:.3f}")


if __name__ == "__main__":
    main()
