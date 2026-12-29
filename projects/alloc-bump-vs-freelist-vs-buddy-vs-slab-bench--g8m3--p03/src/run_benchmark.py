"""Run memory allocator fragmentation & latency benchmark across 3 workloads."""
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
        # Interleave small persistent objects (48B) with medium temporary objects (1500B),
        # free all medium objects, then allocate 4096B blocks to expose external fragmentation.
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
        snap = alloc.stats()
        for _ in range(120):
            total_allocs += 1
            a3, s3 = alloc.alloc(4096)
            steps_list.append(s3)
            if a3 is None:
                failed_allocs += 1
            else:
                live_addrs.append(a3)
    else:
        raise ValueError(workload)

    arr = np.array(steps_list, dtype=np.float64)
    return {
        "internal_frag": float(snap["internal_frag"]),
        "external_frag": float(snap["external_frag"]),
        "fail_rate": float(failed_allocs / max(total_allocs, 1)),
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
    workloads = ["request_burst", "mixed_churn", "sawtooth_adversarial"]
    seeds = [0, 1, 2, 3, 4]

    records = []
    for wl in workloads:
        for name, cls in allocators:
            runs = [run_workload(cls, wl, s) for s in seeds]
            rec = {"workload": wl, "allocator": name}
            for k in runs[0]:
                rec[f"{k}_mean"] = float(np.mean([r[k] for r in runs]))
                rec[f"{k}_std"] = float(np.std([r[k] for r in runs]))
            records.append(rec)

    out = {"capacity_bytes": 1 << 20, "seeds": len(seeds), "records": records}
    with open(os.path.join(RESULTS_DIR, "allocator_metrics.json"), "w") as f:
        json.dump(out, f, indent=2)

    plot_results(records)
    return out


def plot_results(records: list[dict]) -> None:
    names = ["Bump", "FreeList-BestFit", "Binary-Buddy", "Slab-4KiB"]
    colors = ["#6b7280", "#ef4444", "#f59e0b", "#10b981"]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)

    # Panel 1: Mixed Churn Internal vs External Fragmentation
    ax = axes[0]
    x = np.arange(len(names))
    w = 0.36
    sub = [next(r for r in records if r["workload"] == "mixed_churn" and r["allocator"] == n) for n in names]
    ax.bar(x - w / 2, [r["internal_frag_mean"] * 100 for r in sub], w, label="Internal Frag (%)", color="#3b82f6")
    ax.bar(x + w / 2, [r["external_frag_mean"] * 100 for r in sub], w, label="External Frag (%)", color="#f97316")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("Fragmentation (%)")
    ax.set_title("Mixed Churn (3000 ops)\nInternal vs External Fragmentation", fontsize=10.5, fontweight="bold")
    ax.legend(fontsize=8.5)
    ax.grid(True, axis="y", alpha=0.25)

    # Panel 2: Sawtooth Adversarial Failure Rate & External Fragmentation
    ax = axes[1]
    sub2 = [next(r for r in records if r["workload"] == "sawtooth_adversarial" and r["allocator"] == n) for n in names]
    bars = ax.bar(x, [r["fail_rate_mean"] * 100 for r in sub2], width=0.52, color=colors)
    for b, r in zip(bars, sub2):
        ax.annotate(f"{r['fail_rate_mean']*100:.1f}%\n(ext {r['external_frag_mean']*100:.0f}%)", (b.get_x() + b.get_width() / 2, b.get_height()), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=7.8)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("Allocation Failure Rate (%)")
    ax.set_ylim(0, max([r["fail_rate_mean"] * 100 for r in sub2]) + 15)
    ax.set_title("Adversarial Sawtooth Churn\nOOM Failure Rate & Pre-Alloc Ext. Frag", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel 3: Operation Work Units (p50 & p99) on Mixed Churn (log y)
    ax = axes[2]
    ax.bar(x - w / 2, [r["steps_p50_mean"] for r in sub], w, label="p50 steps", color="#0ea5e9")
    ax.bar(x + w / 2, [r["steps_p99_mean"] for r in sub], w, label="p99 steps", color="#6366f1")
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.8)
    ax.set_ylabel("Allocator Search/Split Steps (log)")
    ax.set_title("Mixed Churn Algorithmic Latency\np50 vs p99 Operation Steps", fontsize=10.5, fontweight="bold")
    ax.legend(fontsize=8.5)
    ax.grid(True, axis="y", which="both", alpha=0.25)

    fig.suptitle("Memory Allocator Benchmark: Bump vs Best-Fit FreeList vs Binary Buddy vs 4KiB Slab (1 MiB Arena)", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.02, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "allocator_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    out = run_all()
    print(f"Saved P03 allocator benchmark ({len(out['records'])} records)")
    for r in out["records"]:
        if r["workload"] in ("mixed_churn", "sawtooth_adversarial"):
            print(f"  [{r['workload']:20s}] {r['allocator']:16s} int={r['internal_frag_mean']*100:4.1f}% ext={r['external_frag_mean']*100:4.1f}% fail={r['fail_rate_mean']*100:4.1f}% p99={r['steps_p99_mean']:.1f}")
