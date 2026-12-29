"""Run P04 OPE V2 benchmark: 100 trials, cross-fitted ridge q_hat, ESS/max_w diagnostics, aligned colors."""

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
        ("good_overlap_crossfit_biased", {"log_temp": 1.5, "model_bias": 0.10, "seed_offset": 0}),
        ("low_overlap_crossfit_clean", {"log_temp": 0.45, "model_bias": 0.0, "seed_offset": 1000}),
        ("low_overlap_crossfit_biased", {"log_temp": 0.45, "model_bias": 0.10, "seed_offset": 2000}),
    ]
    estimators = [
        ("DM", eval_dm),
        ("IPS", eval_ips),
        ("SNIPS", eval_snips),
        ("DR", eval_dr),
        ("Switch-DR(10)", lambda ds: eval_switch_dr(ds, tau=10.0)),
    ]
    trials = 100
    summary = {}
    rows = []

    for rname, cfg in regimes:
        summary[rname] = {"diagnostics": {}}
        errs = {ename: [] for ename, _ in estimators}
        esses, max_ws = [], []
        for t in range(trials):
            ds = generate_ope_dataset(
                n=1500,
                log_temp=cfg["log_temp"],
                model_mode="crossfit_ridge",
                model_bias=cfg["model_bias"],
                seed=cfg["seed_offset"] + t,
            )
            esses.append(ds["ess"])
            max_ws.append(ds["max_w"])
            tv = ds["true_value"]
            for ename, fn in estimators:
                errs[ename].append(fn(ds) - tv)
        summary[rname]["diagnostics"] = {
            "ess_mean": round(float(np.mean(esses)), 1),
            "max_w_mean": round(float(np.mean(max_ws)), 1),
        }
        for ename, _ in estimators:
            arr = np.array(errs[ename])
            entry = {
                "rmse": float(np.sqrt(np.mean(arr ** 2))),
                "bias": float(np.mean(arr)),
                "std": float(np.std(arr, ddof=1)),
            }
            summary[rname][ename] = entry
            rows.append({
                "regime": rname,
                "estimator": ename,
                "rmse": round(entry["rmse"], 5),
                "bias": round(entry["bias"], 5),
                "std": round(entry["std"], 5),
                "ess_mean": summary[rname]["diagnostics"]["ess_mean"],
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), sharey=True)
    for ax, (rname, _) in zip(axes, regimes):
        names = [e for e, _ in estimators]
        rmses = [summary[rname][e]["rmse"] for e in names]
        biases = [abs(summary[rname][e]["bias"]) for e in names]
        x = np.arange(len(names))
        ax.bar(x - 0.18, rmses, 0.36, label="RMSE", color="#1f77b4")
        ax.bar(x + 0.18, biases, 0.36, label="|Bias|", color="#ff7f0e")
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=20, ha="right", fontsize=8.5)
        diag = summary[rname]["diagnostics"]
        ax.set_title(f"{rname.replace('_', ' ')}\n(ESS={diag['ess_mean']:.0f}/1500, max_w={diag['max_w_mean']:.0f})", fontsize=9.5)
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend(fontsize=8)
    axes[0].set_ylabel("Estimation Error (shared y-axis)")
    fig.suptitle("Off-Policy Evaluation (100 trials, Cross-Fitted Ridge q_hat, Unclipped Rewards)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "ope_bench.png", dpi=150)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    out = run()
    for r, d in out.items():
        print(f"=== {r} (ESS={d['diagnostics']['ess_mean']}, max_w={d['diagnostics']['max_w_mean']}) ===")
        for e, v in d.items():
            if e == "diagnostics":
                continue
            print(f"  {e:14s} rmse={v['rmse']:.5f} bias={v['bias']:+.5f} std={v['std']:.5f}")
