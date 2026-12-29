"""Run P02 LoRA vs DoRA vs Full-FT V2 benchmark (10 seeds, decoupled RNG, log MSE + alignment)."""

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
    seeds = list(range(10))
    regimes = [("low_rank_r4", 4), ("high_rank_r24", 24)]
    configs = [
        ("Full-FT", lambda t, s: train_full_ft(t, steps=240, lr=0.03)),
        ("LoRA-r2", lambda t, s: train_lora(t, rank=2, steps=240, lr=0.05, seed=1000 + s)),
        ("DoRA-r2", lambda t, s: train_dora(t, rank=2, steps=240, lr=0.05, seed=1000 + s)),
        ("LoRA-r4", lambda t, s: train_lora(t, rank=4, steps=240, lr=0.05, seed=1000 + s)),
        ("DoRA-r4", lambda t, s: train_dora(t, rank=4, steps=240, lr=0.05, seed=1000 + s)),
        ("LoRA-r8", lambda t, s: train_lora(t, rank=8, steps=240, lr=0.05, seed=1000 + s)),
        ("DoRA-r8", lambda t, s: train_dora(t, rank=8, steps=240, lr=0.05, seed=1000 + s)),
        ("RandBasis-r8", lambda t, s: train_lora(t, rank=8, steps=240, lr=0.05, seed=1000 + s, freeze_A=True)),
    ]

    summary = {}
    rows = []
    for rname, true_rank in regimes:
        summary[rname] = {}
        for cname, fn in configs:
            mses, aligns, frobs, times = [], [], [], []
            params = 0
            for s in seeds:
                task = make_adaptation_task(d=48, n_train=240, n_test=200, delta_rank=true_rank, seed=s)
                res = fn(task, s)
                mses.append(res["test_mse"])
                aligns.append(res["alignment"])
                frobs.append(res["rel_frob_err"])
                times.append(res["train_ms"])
                params = res["params"]
            entry = {
                "params": params,
                "test_mse_mean": float(np.mean(mses)),
                "test_mse_std": float(np.std(mses, ddof=1)),
                "rel_frob_mean": float(np.mean(frobs)),
                "alignment_mean": float(np.mean(aligns)),
                "alignment_std": float(np.std(aligns, ddof=1)),
                "train_ms_median": float(np.median(times)),
            }
            summary[rname][cname] = entry
            rows.append({
                "regime": rname, "method": cname, "params": params,
                "test_mse_mean": round(entry["test_mse_mean"], 6),
                "test_mse_std": round(entry["test_mse_std"], 6),
                "rel_frob_mean": round(entry["rel_frob_mean"], 4),
                "alignment_mean": round(entry["alignment_mean"], 4),
                "train_ms_median": round(entry["train_ms_median"], 2),
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    for ax, (rname, true_rank) in zip(axes, regimes):
        methods = list(summary[rname].keys())
        means = [summary[rname][m]["test_mse_mean"] for m in methods]
        stds = [summary[rname][m]["test_mse_std"] for m in methods]
        aligns = [summary[rname][m]["alignment_mean"] for m in methods]
        params = [summary[rname][m]["params"] for m in methods]
        x = np.arange(len(methods))
        cols = ["#333333" if "Full" in m else ("#1f77b4" if "LoRA" in m else ("#2ca02c" if "DoRA" in m else "#ff7f0e")) for m in methods]
        ax.bar(x, means, yerr=stds, capsize=3, color=cols, alpha=0.88)
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{m}\n({p})" for m, p in zip(methods, params)], rotation=25, ha="right", fontsize=8)
        ax.set_ylabel("Test MSE (log scale, lower is better)")
        ax.set_title(f"{rname} (true rank={true_rank})")
        ax.grid(True, axis="y", alpha=0.3)

        ax2 = ax.twinx()
        ax2.plot(x, aligns, color="#d62728", marker="o", lw=1.8, label="Bi-Subspace Alignment")
        ax2.set_ylim(0.0, 1.08)
        ax2.set_ylabel("Bi-Subspace Alignment", color="#d62728")
        ax2.legend(loc="upper left", fontsize=8)
    fig.suptitle("PEFT Geometry Lab (10 seeds, decoupled RNG): Log Test MSE & Bi-Subspace Alignment", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "lora_dora_bench.png", dpi=150)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    out = run()
    for rn, d in out.items():
        print(f"=== {rn} ===")
        for m, v in d.items():
            print(f"  {m:13s} p={v['params']:4d} mse={v['test_mse_mean']:.5f}±{v['test_mse_std']:.5f} align={v['alignment_mean']:.3f} ms={v['train_ms_median']:.1f}")
