"""Run P04 Off-Policy Evaluation (OPE) Bias-Variance benchmark."""

from __future__ import annotations
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ope_estimators import (
    eval_dm,
    eval_dr,
    eval_ips,
    eval_snips,
    eval_switch_dr,
    generate_ope_dataset,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def run() -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("well_covered_biased_dm", {"log_temp": 1.5, "model_bias": 0.12}),
        ("low_overlap_good_dm", {"log_temp": 0.35, "model_bias": 0.02}),
        ("low_overlap_biased_dm", {"log_temp": 0.35, "model_bias": 0.12}),
    ]
    estimators = [
        ("DM", eval_dm),
        ("IPS", eval_ips),
        ("SNIPS", eval_snips),
        ("DR", eval_dr),
        ("Switch-DR(10)", lambda ds: eval_switch_dr(ds, tau=10.0)),
    ]
    trials = 30
    summary = {}
    rows = []

    for rname, cfg in regimes:
        summary[rname] = {}
        errs = {ename: [] for ename, _ in estimators}
        for seed in range(trials):
            ds = generate_ope_dataset(n=2000, log_temp=cfg["log_temp"], model_bias=cfg["model_bias"], seed=seed)
            tv = ds["true_value"]
            for ename, fn in estimators:
                errs[ename].append(fn(ds) - tv)
        for ename, _ in estimators:
            arr = np.array(errs[ename])
            entry = {
                "rmse": float(np.sqrt(np.mean(arr ** 2))),
                "bias": float(np.mean(arr)),
                "std": float(np.std(arr)),
            }
            summary[rname][ename] = entry
            rows.append({
                "regime": rname,
                "estimator": ename,
                "rmse": round(entry["rmse"], 5),
                "bias": round(entry["bias"], 5),
                "std": round(entry["std"], 5),
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=False)
    colors = ["#7f7f7f", "#d62728", "#ff7f0e", "#1f77b4", "#2ca02c"]
    for ax, (rname, _) in zip(axes, regimes):
        names = [e for e, _ in estimators]
        rmses = [summary[rname][e]["rmse"] for e in names]
        biases = [abs(summary[rname][e]["bias"]) for e in names]
        x = np.arange(len(names))
        ax.bar(x - 0.18, rmses, 0.36, label="RMSE", color=colors)
        ax.bar(x + 0.18, biases, 0.36, label="|Bias|", color="#333333", alpha=0.45)
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=20, ha="right", fontsize=8.5)
        ax.set_title(rname.replace("_", " "))
        ax.set_ylabel("Error")
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle("Off-Policy Evaluation (30 trials, N=2000): DM vs IPS vs SNIPS vs DR vs Switch-DR", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "ope_bench.png", dpi=150)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    out = run()
    for r, d in out.items():
        print(f"=== {r} ===")
        for e, v in d.items():
            print(f"  {e:14s} rmse={v['rmse']:.5f} bias={v['bias']:+.5f} std={v['std']:.5f}")
