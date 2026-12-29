"""Run P02 LoRA vs DoRA vs Full-FT adaptation geometry benchmark."""

from __future__ import annotations
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from peft_geometry import make_adaptation_task, train_dora, train_full_ft, train_lora

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def run() -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    seeds = [0, 1, 2, 3, 4]
    regimes = [("low_rank_r4", 4), ("high_rank_r24", 24)]
    configs = [
        ("Full-FT", lambda t, s: train_full_ft(t, steps=220, lr=0.05)),
        ("LoRA-r2", lambda t, s: train_lora(t, rank=2, steps=220, lr=0.05, seed=s)),
        ("DoRA-r2", lambda t, s: train_dora(t, rank=2, steps=220, lr=0.05, seed=s)),
        ("LoRA-r4", lambda t, s: train_lora(t, rank=4, steps=220, lr=0.05, seed=s)),
        ("DoRA-r4", lambda t, s: train_dora(t, rank=4, steps=220, lr=0.05, seed=s)),
        ("LoRA-r8", lambda t, s: train_lora(t, rank=8, steps=220, lr=0.05, seed=s)),
        ("DoRA-r8", lambda t, s: train_dora(t, rank=8, steps=220, lr=0.05, seed=s)),
        ("RandBasis-r8", lambda t, s: train_lora(t, rank=8, steps=220, lr=0.05, seed=s, freeze_A=True)),
    ]

    summary = {}
    rows = []
    for rname, true_rank in regimes:
        summary[rname] = {}
        for cname, fn in configs:
            mses, aligns = [], []
            params = 0
            for s in seeds:
                task = make_adaptation_task(d=48, n_train=240, n_test=200, delta_rank=true_rank, seed=s)
                res = fn(task, s)
                mses.append(res["test_mse"])
                aligns.append(res["alignment"])
                params = res["params"]
            entry = {
                "params": params,
                "test_mse_mean": float(np.mean(mses)),
                "test_mse_std": float(np.std(mses)),
                "alignment_mean": float(np.mean(aligns)),
                "alignment_std": float(np.std(aligns)),
            }
            summary[rname][cname] = entry
            rows.append({
                "regime": rname,
                "method": cname,
                "params": params,
                "test_mse_mean": round(entry["test_mse_mean"], 6),
                "test_mse_std": round(entry["test_mse_std"], 6),
                "alignment_mean": round(entry["alignment_mean"], 4),
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for ax, (rname, true_rank) in zip(axes, regimes):
        methods = list(summary[rname].keys())
        means = [summary[rname][m]["test_mse_mean"] for m in methods]
        stds = [summary[rname][m]["test_mse_std"] for m in methods]
        params = [summary[rname][m]["params"] for m in methods]
        x = np.arange(len(methods))
        cols = ["#333333" if "Full" in m else ("#1f77b4" if "LoRA" in m else ("#2ca02c" if "DoRA" in m else "#ff7f0e")) for m in methods]
        ax.bar(x, means, yerr=stds, capsize=3, color=cols, alpha=0.88)
        ax.set_xticks(x)
        ax.set_xticklabels([f"{m}\n({p})" for m, p in zip(methods, params)], rotation=25, ha="right", fontsize=8)
        ax.set_ylabel("Test MSE (lower is better)")
        ax.set_title(f"Shift Regime: {rname} (true rank={true_rank})")
        ax.grid(True, axis="y", alpha=0.3)
    fig.suptitle("PEFT Geometry Lab (5 seeds): Full-FT vs LoRA vs DoRA vs Random-Basis", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "lora_dora_bench.png", dpi=150)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    out = run()
    for rn, d in out.items():
        print(f"=== {rn} ===")
        for m, v in d.items():
            print(f"  {m:14s} params={v['params']:4d} mse={v['test_mse_mean']:.5f}±{v['test_mse_std']:.5f} align={v['alignment_mean']:.3f}")
