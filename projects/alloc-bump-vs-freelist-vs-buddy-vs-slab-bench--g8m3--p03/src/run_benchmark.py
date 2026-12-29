"""Run V2 memory allocator fragmentation & O(1)-verified latency benchmark."""
from __future__ import annotations

import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from allocators import BuddyAllocator, BumpAllocator, FreeListAllocator, SlabAllocator

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def run_workload(alloc_cls, workload: str, seed: int) -> dict[str, float]:
    rng = np.random.default_rng(seed)
    alloc = alloc_cls(capacity=1 << 20)
    steps_list = []
    live_addrs: list[int] = []
    total_allocs = 0
    failed_allocs = 0
    burst_4k_failed = 0

    if workload == "request_burst":
        for _ in range(1500):
            sz = int(rng.integers(24, 513))
            total_allocs += 1
            addr, st = alloc.alloc(sz)
            steps_list.append(st)
            if addr is None:
                failed_allocs += 1
            else:
                live_addrs.append(addr)
        snap = alloc.stats()
        for addr in live_addrs:
            steps_list.append(alloc.free(addr))
    elif workload == "mixed_churn":
        sizes = [24, 48, 96, 180, 350, 700, 1500, 3000, 6000]
        probs = [0.22, 0.20, 0.18, 0.14, 0.10, 0.07, 0.05, 0.03, 0.01]
        for _ in range(3000):
            if len(live_addrs) < 400 or (len(live_addrs) < 700 and rng.random() < 0.55):
                sz = int(rng.choice(sizes, p=probs))
                total_allocs += 1
                addr, st = alloc.alloc(sz)
                steps_list.append(st)
                if addr is None:
                    failed_allocs += 1
                else:
                    live_addrs.append(addr)
            else:
                idx = int(rng.integers(0, len(live_addrs)))
                addr = live_addrs.pop(idx)
                steps_list.append(alloc.free(addr))
        snap = alloc.stats()
    elif workload == "sawtooth_adversarial":
        temps = []
        for _ in range(520):
            total_allocs += 2
            a1, s1 = alloc.alloc(48)
            a2, s2 = alloc.alloc(1500)
            steps_list.extend([s1, s2])
            if a1 is None:
                failed_allocs += 1
            else:
                live_addrs.append(a1)
            if a2 is None:
                failed_allocs += 1
            else:
                temps.append(a2)
        for addr in temps:
            steps_list.append(alloc.free(addr))
        pre_ext_frag = alloc.stats()["external_frag"]
        for _ in range(120):
            total_allocs += 1
            a3, s3 = alloc.alloc(4096)
            steps_list.append(s3)
            if a3 is None:
                failed_allocs += 1
                burst_4k_failed += 1
            else:
                live_addrs.append(a3)
        snap = alloc.stats()
        snap["pre_burst_ext_frag"] = pre_ext_frag
    else:
        raise ValueError(workload)

    arr = np.array(steps_list, dtype=np.float64)
    return {
        "internal_frag": float(snap["internal_frag"]),
        "external_frag": float(snap.get("pre_burst_ext_frag", snap["external_frag"])),
        "fail_rate": float(failed_allocs / max(total_allocs, 1)),
        "burst_4k_fail_rate": float(burst_4k_failed / 120.0) if workload == "sawtooth_adversarial" else 0.0,
        "steps_p50": float(np.percentile(arr, 50)),
        "steps_p99": float(np.percentile(arr, 99)),
        "peak_kb": float(snap["peak_reserved"] / 1024.0),
    }


def run_all() -> dict:
    allocators = [
        ("Bump", BumpAllocator),
        ("FreeList-BestFit", FreeListAllocator),
        ("Binary-Buddy", BuddyAllocator),
        ("Slab-4KiB", SlabAllocator),
    ]
    workloads = [("request_burst", [0, 1, 2, 3, 4]), ("mixed_churn", [0, 1, 2, 3, 4]), ("sawtooth_adversarial", [0])]

    records = []
    for wl, seeds in workloads:
        for name, cls in allocators:
            runs = [run_workload(cls, wl, s) for s in seeds]
            rec = {"workload": wl, "allocator": name, "runs": len(runs)}
            for k in runs[0]:
                rec[f"{k}_mean"] = float(np.mean([r[k] for r in runs]))
                rec[f"{k}_std"] = float(np.std([r[k] for r in runs], ddof=1)) if len(runs) > 1 else 0.0
            records.append(rec)

    out = {"capacity_bytes": 1 << 20, "records": records}
    with open(os.path.join(RESULTS_DIR, "allocator_metrics.json"), "w") as f:
        json.dump(out, f, indent=2)

    plot_results(records)
    return out


def plot_results(records: list[dict]) -> None:
    names = ["Bump", "FreeList-BestFit", "Binary-Buddy", "Slab-4KiB"]
    colors = ["#6b7280", "#ef4444", "#f59e0b", "#10b981"]
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.9), dpi=160)

    # Panel 1: Mixed Churn Committed Internal vs External/Unreclaimed Waste
    ax = axes[0]
    x = np.arange(len(names))
    w = 0.36
    sub = [next(r for r in records if r["workload"] == "mixed_churn" and r["allocator"] == n) for n in names]
    ax.bar(x - w / 2, [r["internal_frag_mean"] * 100 for r in sub], w, label="Committed Internal (%)", color="#3b82f6")
    ax.bar(x + w / 2, [r["external_frag_mean"] * 100 for r in sub], w, label="External / Unreclaimed (%)", color="#f97316")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("Fragmentation / Waste (%)")
    ax.set_title("Mixed Churn (3000 ops, 5 seeds)\nCommitted Internal vs External Waste", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=8.3)
    ax.grid(True, axis="y", alpha=0.25)

    # Panel 2: Sawtooth Adversarial 4KiB Burst Failure Rate (denominator=120)
    ax = axes[1]
    sub2 = [next(r for r in records if r["workload"] == "sawtooth_adversarial" and r["allocator"] == n) for n in names]
    vals2 = [r["burst_4k_fail_rate_mean"] * 100 for r in sub2]
    bars = ax.bar(x, vals2, width=0.52, color=colors)
    for b, r in zip(bars, sub2):
        ax.annotate(f"{r['burst_4k_fail_rate_mean']*100:.1f}%\n(ext {r['external_frag_mean']*100:.0f}%)", (b.get_x() + b.get_width() / 2, b.get_height()), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=8.0)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("4KiB Burst Failure Rate (%)")
    ax.set_ylim(0, max(vals2 + [10.0]) * 1.32)
    ax.set_title("Adversarial Sawtooth (Deterministic)\n4KiB Burst OOM Rate (n=120) & Pre-Burst Ext. Frag", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel 3: Operation Work Units (p50 & p99) on Mixed Churn (log y) with labels
    ax = axes[2]
    p50s = [r["steps_p50_mean"] for r in sub]
    p99s = [r["steps_p99_mean"] for r in sub]
    b1 = ax.bar(x - w / 2, p50s, w, label="p50 steps", color="#0ea5e9")
    b2 = ax.bar(x + w / 2, p99s, w, label="p99 steps", color="#6366f1")
    for b, v in zip(b2, p99s):
        ax.annotate(f"{v:.1f}", (b.get_x() + b.get_width() / 2, v), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7.8)
    ax.set_yscale("log")
    ax.set_ylim(0.8, max(p99s) * 2.2)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("Allocator Steps (log)")
    ax.set_title("Mixed Churn Algorithmic Latency\np50 vs p99 Steps (O(1) Per-Page Slab)", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=8.3)
    ax.grid(True, axis="y", which="both", alpha=0.25)

    fig.suptitle("Memory Allocator Benchmark: Bump vs Best-Fit FreeList vs Binary Buddy vs O(1) Slab (1 MiB Arena)", fontsize=11.8, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.02, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "allocator_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    out = run_all()
    print(f"Saved P03 V2 allocator benchmark ({len(out['records'])} records)")
    for r in out["records"]:
        if r["workload"] in ("mixed_churn", "sawtooth_adversarial"):
            print(f"  [{r['workload']:20s}] {r['allocator']:16s} int={r['internal_frag_mean']*100:4.1f}% ext={r['external_frag_mean']*100:4.1f}% 4k_fail={r['burst_4k_fail_rate_mean']*100:4.1f}% p99={r['steps_p99_mean']:.1f}")
