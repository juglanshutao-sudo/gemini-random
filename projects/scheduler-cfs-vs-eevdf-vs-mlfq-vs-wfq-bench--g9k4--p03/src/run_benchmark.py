"""Run P03 CPU scheduler benchmark and render 3-panel chart."""
from __future__ import annotations
import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from schedulers import generate_workload, simulate_scheduler

RESULTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    policies = ["RR", "MLFQ", "CFS", "EEVDF"]
    workloads = ["interactive_plus_hogs", "latency_sensitive_slices"]
    seeds = [0, 1, 2, 3, 4]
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
                "turn_p99_std": float(np.std([r["inter_turn_p99"] for r in runs])),
                "jain_mean": float(np.mean([r["hog_jain_fairness"] for r in runs])),
                "ctx_mean": float(np.mean([r["ctx_switches"] for r in runs])),
            })

    (RESULTS_DIR / "scheduler_metrics.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    fig.suptitle("CPU Scheduler Lab: RR vs MLFQ vs Linux CFS vs Linux EEVDF (5 Seeds)", fontsize=13.5, fontweight="bold", y=0.99)
    x = np.arange(len(policies))
    w = 0.36

    # Panel 1: interactive_plus_hogs turnaround p50 vs p99
    ax = axes[0]
    sub = [r for r in records if r["workload"] == "interactive_plus_hogs"]
    b1 = ax.bar(x - w/2, [r["turn_p50"] for r in sub], w, color="#3a86ff", label="p50 Turnaround")
    b2 = ax.bar(x + w/2, [r["turn_p99"] for r in sub], w, color="#e63946", label="p99 Turnaround")
    for bar in b2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.2, f"{h:.1f}", ha="center", va="bottom", fontsize=8.5)
    ax.set_title("Interactive + CPU Hogs\nInteractive Turnaround Latency (ticks)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(policies)
    ax.set_ylabel("Latency (ticks, lower is better)")
    ax.set_ylim(0, max(r["turn_p99"] for r in sub) * 1.18)
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(frameon=True, fontsize=8.8)

    # Panel 2: latency_sensitive_slices p99
    ax = axes[1]
    sub2 = [r for r in records if r["workload"] == "latency_sensitive_slices"]
    colors = ["#6c757d", "#f4a261", "#3a86ff", "#2a9d8f"]
    bars = ax.bar(x, [r["turn_p99"] for r in sub2], 0.55, yerr=[r["turn_p99_std"] for r in sub2], capsize=4, color=colors)
    for bar, r in zip(bars, sub2):
        h = r["turn_p99"] + r["turn_p99_std"]
        ax.text(bar.get_x() + bar.get_width()/2, h + 1.2, f"{r['turn_p99']:.1f}", ha="center", va="bottom", fontsize=8.8)
    ax.set_title("Latency-Sensitive Short Slices\nInteractive p99 Turnaround (mean +/- SD)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(policies)
    ax.set_ylabel("p99 Turnaround (ticks)")
    ax.set_ylim(0, max(r["turn_p99"] + r["turn_p99_std"] for r in sub2) * 1.2)
    ax.grid(True, axis="y", alpha=0.25)

    # Panel 3: Fairness vs Context Switches
    ax = axes[2]
    ax2 = ax.twinx()
    b_j = ax.bar(x - w/2, [r["jain_mean"] for r in sub], w, color="#2a9d8f", label="Hog Jain Fairness")
    b_c = ax2.bar(x + w/2, [r["ctx_mean"] for r in sub], w, color="#8338ec", alpha=0.82, label="Context Switches")
    ax.set_title("Batch Fairness vs Context-Switch Overhead\n(Interactive + Hogs)", fontsize=11, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(policies)
    ax.set_ylabel("Jain Fairness Index (0-1)", color="#2a9d8f")
    ax.set_ylim(0, 1.15)
    ax2.set_ylabel("Context Switches", color="#8338ec")
    ax.grid(True, axis="y", alpha=0.25)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, frameon=True, fontsize=8.2, loc="upper right")

    fig.tight_layout(rect=[0, 0.0, 1, 0.94])
    fig.savefig(RESULTS_DIR / "scheduler_benchmark.png", dpi=160)
    plt.close(fig)
    print("Saved P03 V1 benchmark")
    for r in records:
        print(f"  [{r['workload']:24s}] {r['policy']:5s} p50={r['turn_p50']:5.1f} p99={r['turn_p99']:5.1f} jain={r['jain_mean']:.3f} ctx={r['ctx_mean']:.0f}")


if __name__ == "__main__":
    main()
