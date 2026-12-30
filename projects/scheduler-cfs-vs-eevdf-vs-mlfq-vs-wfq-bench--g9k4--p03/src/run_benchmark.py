"""Run P03 V2 CPU scheduler benchmark (5 policies incl. WFQ, 10 seeds, ddof=1)."""
from __future__ import annotations
import json, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from schedulers import generate_workload, simulate_scheduler

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    policies = ["RR", "MLFQ", "WFQ", "CFS", "EEVDF"]
    workloads = ["interactive_plus_hogs", "latency_sensitive_slices"]
    seeds = list(range(10))
    records = []
    for wl in workloads:
        for pol in policies:
            runs = [simulate_scheduler(pol, generate_workload(wl, seed=s)) for s in seeds]
            records.append({
                "workload": wl,
                "policy": pol,
                "resp_p50": float(np.mean([r["inter_resp_p50"] for r in runs])),
                "resp_p99": float(np.mean([r["inter_resp_p99"] for r in runs])),
                "turn_p50": float(np.mean([r["inter_turn_p50"] for r in runs])),
                "turn_p99": float(np.mean([r["inter_turn_p99"] for r in runs])),
                "turn_p99_std": float(np.std([r["inter_turn_p99"] for r in runs], ddof=1)),
                "jain_mean": float(np.mean([r["hog_jain_fairness"] for r in runs])),
                "jain_std": float(np.std([r["hog_jain_fairness"] for r in runs], ddof=1)),
                "ctx_mean": float(np.mean([r["ctx_switches"] for r in runs])),
            })

    (RESULTS_DIR / "scheduler_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.3), dpi=160)
    fig.suptitle("CPU Scheduler Lab: RR vs MLFQ vs WFQ vs Linux CFS vs Linux EEVDF (150 Interactive Tasks, 10 Seeds)", fontsize=12.8, fontweight="bold", y=0.99)
    x = np.arange(len(policies))
    w = 0.36

    ax = axes[0]
    sub = [r for r in records if r["workload"] == "interactive_plus_hogs"]
    b1 = ax.bar(x - w/2, [r["turn_p50"] for r in sub], w, color="#3a86ff", label="p50 Turnaround")
    b2 = ax.bar(x + w/2, [r["turn_p99"] for r in sub], w, yerr=[r["turn_p99_std"] for r in sub], capsize=3, color="#e63946", label="p99 Turnaround (+/- SD)")
    for bar, r in zip(b2, sub):
        h = r["turn_p99"] + r["turn_p99_std"]
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.5, f"{r['turn_p99']:.1f}", ha="center", va="bottom", fontsize=8.0)
    ax.set_title("Interactive + CPU Hogs\nTurnaround Latency (ticks)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(policies)
    ax.set_ylabel("Latency (ticks, lower is better)")
    ax.set_ylim(0, max(r["turn_p99"] + r["turn_p99_std"] for r in sub) * 1.22)
    ax.grid(True, axis="y", alpha=0.25); ax.legend(frameon=True, fontsize=8.2)

    ax = axes[1]
    sub2 = [r for r in records if r["workload"] == "latency_sensitive_slices"]
    colors = ["#6c757d", "#f4a261", "#8338ec", "#3a86ff", "#2a9d8f"]
    bars = ax.bar(x, [r["turn_p99"] for r in sub2], 0.54, yerr=[r["turn_p99_std"] for r in sub2], capsize=3.5, color=colors)
    for bar, r in zip(bars, sub2):
        h = r["turn_p99"] + r["turn_p99_std"]
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.2, f"{r['turn_p99']:.1f}", ha="center", va="bottom", fontsize=8.3)
    ax.set_title("Latency-Sensitive Short Slices\nInteractive p99 Turnaround (+/- SD)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(policies)
    ax.set_ylabel("p99 Turnaround (ticks)")
    ax.set_ylim(0, max(r["turn_p99"] + r["turn_p99_std"] for r in sub2) * 1.22)
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    ax2 = ax.twinx()
    ax.bar(x - w/2, [r["jain_mean"] for r in sub], w, color="#2a9d8f", label="Hog Jain Fairness")
    bc = ax2.bar(x + w/2, [r["ctx_mean"] for r in sub], w, color="#8338ec", alpha=0.82, label="Context Switches")
    for bar, r in zip(bc, sub):
        ax2.text(bar.get_x() + bar.get_width()/2, r["ctx_mean"] + 8, f"{r['ctx_mean']:.0f}", ha="center", va="bottom", fontsize=7.6, color="#5a189a")
    ax.set_title("Batch Fairness vs Context Switches\n(Interactive + Hogs)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(policies)
    ax.set_ylabel("Jain Fairness Index (0-1)", color="#2a9d8f"); ax.set_ylim(0, 1.25)
    ax2.set_ylabel("Context Switches", color="#8338ec"); ax2.set_ylim(0, max(r["ctx_mean"] for r in sub) * 1.28)
    ax.grid(True, axis="y", alpha=0.25)
    l1, lb1 = ax.get_legend_handles_labels(); l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, frameon=True, fontsize=8.0, loc="upper left")

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "scheduler_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P03 V2 benchmark")
    for r in records:
        print(f"  [{r['workload']:24s}] {r['policy']:5s} p50={r['turn_p50']:5.1f} p99={r['turn_p99']:5.1f} jain={r['jain_mean']:.3f} ctx={r['ctx_mean']:.0f}")


if __name__ == "__main__":
    main()
