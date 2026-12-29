#!/usr/bin/env python3
"""
P15 Exploratory R&D: Write-Ahead Log (WAL) Durability Policies under Bursty Write Arrivals (12 Seeds).
V3 Methodological Upgrade:
  - Move `import math` to top and align docstring arrival rate (0.25 req/ms quiet, 3.0 req/ms burst -> rho ~ 6.3x for Sync_Per_Write).
  - Add realistic batch-size-dependent fsync cost (fsync_ms + 0.02 * batch_size) for Group_Commit.
  - Model realistic flush completion window (flush_start + fsync_ms <= crash_time) in Periodic_Flush_50ms.
  - Format sub-1ms chart labels with .2f precision.
Refutable Hypotheses (12 seeds, 2500 bursty writes, fsync_ms=4.0):
- H1: Group_Commit achieves >= 4.0x higher durable throughput and >= 60% lower P99 commit latency than Sync_Per_Write
      with 0.0% acknowledged data loss on simulated random crash.
- H2: Periodic_Flush_50ms achieves < 1.0 ms P99 ack latency but exposes >= 15 acknowledged writes on average to crash data loss.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_arrivals(rng: np.random.Generator, n_writes: int = 2500) -> np.ndarray:
    """Bursty Poisson-modulated arrival times (ms): alternating quiet (0.25 req/ms) and burst (3.0 req/ms) phases."""
    times = np.empty(n_writes, dtype=float)
    t = 0.0
    for i in range(n_writes):
        in_burst = (int(t // 80.0) % 2) == 1
        rate = 3.0 if in_burst else 0.25
        t += float(rng.exponential(1.0 / rate))
        times[i] = t
    return times


def sim_sync_per_write(arrivals: np.ndarray, fsync_ms: float = 4.0) -> dict:
    disk_free = 0.0
    lats = np.empty(len(arrivals))
    for i, a in enumerate(arrivals):
        start = max(a, disk_free)
        fin = start + fsync_ms
        disk_free = fin
        lats[i] = fin - a
    total_ms = disk_free - arrivals[0]
    return {
        "throughput_wps": len(arrivals) / (total_ms / 1000.0),
        "p99_latency_ms": float(np.percentile(lats, 99)),
        "fsync_count": len(arrivals),
        "crash_lost_writes": 0.0,
    }


def sim_group_commit(arrivals: np.ndarray, fsync_ms: float = 4.0, per_write_ms: float = 0.02, max_batch: int = 32) -> dict:
    n = len(arrivals)
    disk_free = 0.0
    lats = np.empty(n)
    i = 0
    fsyncs = 0
    while i < n:
        start = max(arrivals[i], disk_free)
        j = i + 1
        while j < n and (j - i) < max_batch and arrivals[j] <= start:
            j += 1
        batch_sz = j - i
        fin = start + fsync_ms + per_write_ms * batch_sz
        disk_free = fin
        fsyncs += 1
        for k in range(i, j):
            lats[k] = fin - arrivals[k]
        i = j
    total_ms = disk_free - arrivals[0]
    return {
        "throughput_wps": n / (total_ms / 1000.0),
        "p99_latency_ms": float(np.percentile(lats, 99)),
        "fsync_count": fsyncs,
        "crash_lost_writes": 0.0,
    }


def sim_periodic_flush(
    arrivals: np.ndarray,
    rng: np.random.Generator,
    flush_period_ms: float = 50.0,
    fsync_ms: float = 4.0,
    ram_ack_ms: float = 0.15,
) -> dict:
    n = len(arrivals)
    total_ms = (arrivals[-1] + ram_ack_ms) - arrivals[0]
    crashes = rng.uniform(arrivals[0] + flush_period_ms + fsync_ms, arrivals[-1], size=50)
    lost = []
    for ct in crashes:
        # Only flushes that STARTED at k*period AND COMPLETED (k*period + fsync_ms <= ct) are durable
        durable_k = math.floor((ct - fsync_ms) / flush_period_ms)
        last_durable_cutoff = max(0.0, durable_k * flush_period_ms)
        cnt = int(np.sum((arrivals > last_durable_cutoff) & (arrivals + ram_ack_ms <= ct)))
        lost.append(cnt)
    return {
        "throughput_wps": n / (total_ms / 1000.0),
        "p99_latency_ms": ram_ack_ms,
        "fsync_count": int(math.ceil(arrivals[-1] / flush_period_ms)),
        "crash_lost_writes": float(np.mean(lost)),
    }


def run_experiment(seeds: int = 12, out_dir: Path | None = None) -> dict:
    policies = ["Sync_Per_Write", "Group_Commit", "Periodic_Flush_50ms"]
    store = {p: {"wps": [], "p99": [], "lost": [], "fsyncs": []} for p in policies}
    offered_rates = []

    for s in range(seeds):
        arr = generate_arrivals(np.random.default_rng(15000 + s), n_writes=2500)
        offered_rates.append(len(arr) / ((arr[-1] - arr[0]) / 1000.0))
        res_map = {
            "Sync_Per_Write": sim_sync_per_write(arr),
            "Group_Commit": sim_group_commit(arr),
            "Periodic_Flush_50ms": sim_periodic_flush(arr, np.random.default_rng(25000 + s)),
        }
        for p, m in res_map.items():
            store[p]["wps"].append(m["throughput_wps"])
            store[p]["p99"].append(m["p99_latency_ms"])
            store[p]["lost"].append(m["crash_lost_writes"])
            store[p]["fsyncs"].append(m["fsync_count"])

    summary = {}
    for p in policies:
        summary[p] = {
            "mean_throughput_wps": round(float(np.mean(store[p]["wps"])), 1),
            "std_throughput_wps": round(float(np.std(store[p]["wps"], ddof=1)), 1),
            "mean_p99_ms": round(float(np.mean(store[p]["p99"])), 2),
            "std_p99_ms": round(float(np.std(store[p]["p99"], ddof=1)), 2),
            "mean_crash_lost_writes": round(float(np.mean(store[p]["lost"])), 2),
            "mean_fsyncs": round(float(np.mean(store[p]["fsyncs"])), 1),
        }

    spw = summary["Sync_Per_Write"]
    gc = summary["Group_Commit"]
    pf = summary["Periodic_Flush_50ms"]
    mean_offered_wps = float(np.mean(offered_rates))
    res = {
        "seeds": seeds,
        "n_writes": 2500,
        "fsync_ms": 4.0,
        "mean_offered_load_wps": round(mean_offered_wps, 1),
        "sync_per_write_overload_rho": round(mean_offered_wps / 250.0, 2),
        "summary": summary,
        "derived_metrics": {
            "h1_gc_throughput_speedup_vs_spw": round(gc["mean_throughput_wps"] / max(spw["mean_throughput_wps"], 1e-9), 2),
            "h1_gc_p99_cut_pct_vs_spw": round((spw["mean_p99_ms"] - gc["mean_p99_ms"]) / max(spw["mean_p99_ms"], 1e-9) * 100.0, 2),
            "h1_gc_crash_loss": gc["mean_crash_lost_writes"],
            "h2_pf_p99_ms": pf["mean_p99_ms"],
            "h2_pf_crash_lost_writes": pf["mean_crash_lost_writes"],
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.6), dpi=150)
        labels = ["Sync Per\nWrite", "Group\nCommit", "Periodic\nFlush (50ms)"]
        colors = ["#e75a4b", "#28b463", "#2e86c1"]

        m1 = [summary[p]["mean_throughput_wps"] for p in policies]
        s1 = [summary[p]["std_throughput_wps"] for p in policies]
        b1 = axes[0].bar(labels, m1, yerr=s1, capsize=5, color=colors, width=0.52)
        axes[0].set_title("Sustained Write Throughput (writes/sec)", fontsize=11)
        axes[0].set_ylabel("Throughput (writes/s)")
        axes[0].set_ylim(0, max(m1) * 1.28)
        axes[0].grid(axis="y", alpha=0.25)
        for bar, mv, sv in zip(b1, m1, s1):
            axes[0].text(bar.get_x() + bar.get_width() / 2, mv + sv + max(m1) * 0.03, f"{mv:.0f}/s", ha="center", va="bottom", fontsize=9, fontweight="bold")

        m2 = [summary[p]["mean_p99_ms"] for p in policies]
        s2 = [summary[p]["std_p99_ms"] for p in policies]
        b2 = axes[1].bar(labels, m2, yerr=s2, capsize=5, color=colors, width=0.52)
        axes[1].set_title("P99 Commit Latency (ms) & Crash Loss", fontsize=11)
        axes[1].set_ylabel("P99 Commit Latency (ms, log scale)")
        axes[1].set_yscale("log")
        axes[1].set_ylim(0.05, max(m2) * 5.0)
        axes[1].grid(axis="y", alpha=0.25)
        for bar, mv, p in zip(b2, m2, policies):
            lost = summary[p]["mean_crash_lost_writes"]
            ms_str = f"{mv:.2f}ms" if mv < 1.0 else f"{mv:.1f}ms"
            tag = f"{ms_str}\n(loss={lost:.1f})"
            axes[1].text(bar.get_x() + bar.get_width() / 2, mv * 1.38, tag, ha="center", va="bottom", fontsize=8.5, fontweight="bold")

        fig.suptitle(f"P15 WAL Group Commit vs Sync-Per-Write vs Periodic Flush (Overload rho={res['sync_per_write_overload_rho']}x, {seeds} Seeds)", fontsize=11.5, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    arr = generate_arrivals(np.random.default_rng(1), n_writes=300)
    m_spw = sim_sync_per_write(arr)
    m_gc = sim_group_commit(arr)
    assert m_gc["throughput_wps"] > m_spw["throughput_wps"] and m_gc["crash_lost_writes"] == 0.0
    print(f"wal_lab self-test: PASS (gc={m_gc['throughput_wps']:.0f}/s vs spw={m_spw['throughput_wps']:.0f}/s)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    print(json.dumps(run_experiment(args.seeds, out_dir=Path(__file__).resolve().parent), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
