"""V1 Benchmark for P04: Offline PELT vs Binary Segmentation vs Online CUSUM vs BOCPD."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from changepoint_algos import pelt_detect, binseg_detect, cusum_online, bocpd_online, f1_within_margin, generate_series

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    seeds = list(range(10))
    regimes = ["mean_shift", "variance_shift"]
    algos = ["PELT", "BinSeg", "CUSUM", "BOCPD"]
    summary = {}
    for reg in regimes:
        summary[reg] = {}
        for a in algos:
            f1s, ms = [], []
            for s in seeds:
                x, true_cps = generate_series(reg, s)
                t0 = time.perf_counter()
                if a == "PELT":
                    pred = pelt_detect(x, penalty=18.0, min_size=10, model="normal")
                elif a == "BinSeg":
                    pred = binseg_detect(x, penalty=18.0, min_size=10, model="normal")
                elif a == "CUSUM":
                    pred = cusum_online(x, threshold=7.0, drift=0.5)
                else:
                    pred = bocpd_online(x, hazard=1.0 / 100.0, prob_thresh=0.45)
                ms.append((time.perf_counter() - t0) * 1000.0)
                f1s.append(f1_within_margin(true_cps, pred, margin=14))
            summary[reg][a] = {"f1_mean": float(np.mean(f1s)), "f1_sd": float(np.std(f1s)), "ms_median": float(np.median(ms))}

    payload = {"metadata": {"n_seeds": len(seeds), "seeds": seeds, "T": 320, "margin": 14}, "regimes": summary}
    (RESULTS_DIR / "changepoint_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=160)
    cols = {"PELT": "#1f77b4", "BinSeg": "#ff7f0e", "CUSUM": "#d62728", "BOCPD": "#2ca02c"}
    x = np.arange(len(regimes))
    w = 0.19
    ax = axes[0]
    for i, a in enumerate(algos):
        m = [summary[r][a]["f1_mean"] for r in regimes]
        sd = [summary[r][a]["f1_sd"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, m, w, yerr=sd, capsize=3, color=cols[a], label=a)
    ax.set_xticks(x)
    ax.set_xticklabels(["Mean-Shift\n(3 CPs)", "Variance-Shift\n(Zero Mean, 3 CPs)"], fontsize=9)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("Detection F1 Score (±14 Steps)")
    ax.set_title("Change-Point F1 Across Mean vs Variance Shifts (10 Seeds)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right", ncol=2)

    ax = axes[1]
    for i, a in enumerate(algos):
        ms = [summary[r][a]["ms_median"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, ms, w, color=cols[a], label=a)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Mean-Shift", "Variance-Shift"], fontsize=9)
    ax.set_ylabel("Median Runtime (ms, log)")
    ax.set_title("Detection Latency (T=320, Offline vs Online)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right")

    fig.suptitle("Time-Series Change-Point Detection: PELT vs BinSeg vs CUSUM vs BOCPD (10 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(RESULTS_DIR / "changepoint_benchmark.png")
    plt.close(fig)
    print(f"P04 V1 done: Mean PELT={summary['mean_shift']['PELT']['f1_mean']:.3f}, BOCPD={summary['mean_shift']['BOCPD']['f1_mean']:.3f} | Var PELT={summary['variance_shift']['PELT']['f1_mean']:.3f}, CUSUM={summary['variance_shift']['CUSUM']['f1_mean']:.3f}")


if __name__ == "__main__":
    main()
