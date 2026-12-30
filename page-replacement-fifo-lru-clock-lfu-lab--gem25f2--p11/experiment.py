#!/usr/bin/env python3
"""
Exploratory Lab P11: Page Replacement Policies (FIFO vs Clock vs LRU vs LFU).
Evaluates hit rate across 12 fixed seeds under two distinct memory access regimes:
(1) Zipfian Hot-Set workload and (2) Cyclic Scan + Hot-Set workload.
"""

from __future__ import annotations

import argparse
import gc
import heapq
import json
import math
import random
import sys
import time
from collections import OrderedDict, deque
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [101 + i * 17 for i in range(12)]
CAPACITY = 64
NUM_ACCESSES = 6000
UNIVERSE = 512


def sim_fifo(trace: List[int], cap: int) -> float:
    q: deque[int] = deque()
    present = set()
    hits = 0
    for p in trace:
        if p in present:
            hits += 1
        else:
            if len(present) >= cap:
                ev = q.popleft()
                present.remove(ev)
            present.add(p)
            q.append(p)
    return hits / len(trace)


def sim_clock(trace: List[int], cap: int) -> float:
    frames: List[int] = [-1] * cap
    ref: List[int] = [0] * cap
    pos: Dict[int, int] = {}
    hand = 0
    hits = 0
    for p in trace:
        if p in pos:
            hits += 1
            ref[pos[p]] = 1
        else:
            while True:
                if frames[hand] == -1:
                    frames[hand] = p
                    ref[hand] = 1
                    pos[p] = hand
                    hand = (hand + 1) % cap
                    break
                if ref[hand] == 0:
                    del pos[frames[hand]]
                    frames[hand] = p
                    ref[hand] = 1
                    pos[p] = hand
                    hand = (hand + 1) % cap
                    break
                ref[hand] = 0
                hand = (hand + 1) % cap
    return hits / len(trace)


def sim_lru(trace: List[int], cap: int) -> float:
    od: OrderedDict[int, None] = OrderedDict()
    hits = 0
    for p in trace:
        if p in od:
            hits += 1
            od.move_to_end(p)
        else:
            if len(od) >= cap:
                od.popitem(last=False)
            od[p] = None
    return hits / len(trace)


def sim_lfu(trace: List[int], cap: int) -> float:
    freq: Dict[int, int] = {}
    last_used: Dict[int, int] = {}
    heap: List[Tuple[int, int, int]] = []
    hits = 0
    for t, p in enumerate(trace):
        if p in freq:
            hits += 1
            freq[p] += 1
            last_used[p] = t
            heapq.heappush(heap, (freq[p], t, p))
        else:
            if len(freq) >= cap:
                while heap:
                    f, lu, cand = heapq.heappop(heap)
                    if cand in freq and freq[cand] == f and last_used[cand] == lu:
                        del freq[cand]
                        del last_used[cand]
                        break
            freq[p] = 1
            last_used[p] = t
            heapq.heappush(heap, (1, t, p))
    return hits / len(trace)


def gen_zipf_trace(seed: int, n: int, universe: int, alpha: float = 1.15) -> List[int]:
    rng = np.random.default_rng(seed)
    ranks = np.arange(1, universe + 1, dtype=np.float64)
    probs = ranks ** (-alpha)
    probs /= probs.sum()
    return rng.choice(universe, size=n, p=probs).tolist()


def gen_scan_hot_trace(seed: int, n: int, cap: int) -> List[int]:
    rng = random.Random(seed)
    scan_len = cap + 12  # 76 > 64 triggers cyclic scan thrashing for LRU/FIFO
    hot_pages = list(range(1000, 1000 + 24))
    trace: List[int] = []
    scan_idx = 0
    for _ in range(n):
        if rng.random() < 0.30:
            # Hot working set (24 pages)
            trace.append(hot_pages[rng.randrange(len(hot_pages))])
        else:
            trace.append(scan_idx)
            scan_idx = (scan_idx + 1) % scan_len
    return trace


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    algos = {
        "FIFO": sim_fifo,
        "Clock": sim_clock,
        "LRU": sim_lru,
        "LFU": sim_lfu,
    }
    workloads = {
        "zipf": lambda s: gen_zipf_trace(s, NUM_ACCESSES, UNIVERSE, alpha=1.15),
        "scan_hot": lambda s: gen_scan_hot_trace(s, NUM_ACCESSES, CAPACITY),
    }

    # Warmup
    warm = gen_zipf_trace(1, 500, 128)
    for fn in algos.values():
        fn(warm, 16)
    gc.collect()

    raw: Dict[str, Dict[str, List[float]]] = {w: {a: [] for a in algos} for w in workloads}
    times_ms: Dict[str, Dict[str, List[float]]] = {w: {a: [] for a in algos} for w in workloads}

    for wname, wgen in workloads.items():
        for s in SEEDS:
            trace = wgen(s)
            for aname, afn in algos.items():
                t0 = time.perf_counter()
                hr = afn(trace, CAPACITY)
                dt = (time.perf_counter() - t0) * 1000.0
                raw[wname][aname].append(hr * 100.0)
                times_ms[wname][aname].append(dt)

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for wname in workloads:
        summary[wname] = {}
        for aname in algos:
            arr = np.array(raw[wname][aname])
            tarr = np.array(times_ms[wname][aname])
            summary[wname][aname] = {
                "hit_rate_mean_pct": round(float(arr.mean()), 3),
                "hit_rate_std_pct": round(float(arr.std(ddof=1)), 3),
                "time_ms_mean": round(float(tarr.mean()), 3),
            }

    # Evaluate falsifiable hypothesis
    # H1: On Zipfian workload, LRU and Clock beat FIFO by >= 5% and >= 4% relative hit rate
    fifo_z = summary["zipf"]["FIFO"]["hit_rate_mean_pct"]
    lru_z = summary["zipf"]["LRU"]["hit_rate_mean_pct"]
    clk_z = summary["zipf"]["Clock"]["hit_rate_mean_pct"]
    h1_pass = ((lru_z - fifo_z) / max(fifo_z, 1e-6) >= 0.05) and ((clk_z - fifo_z) / max(fifo_z, 1e-6) >= 0.04)

    # H2: On Scan+Hot workload, LFU resists scan pollution and beats LRU by >= 10.0 percentage points
    lfu_s = summary["scan_hot"]["LFU"]["hit_rate_mean_pct"]
    lru_s = summary["scan_hot"]["LRU"]["hit_rate_mean_pct"]
    h2_pass = (lfu_s - lru_s) >= 10.0

    if h1_pass and h2_pass:
        verdict = "成立"
        verdict_en = "Supported"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
        verdict_en = "Partially Supported"
    else:
        verdict = "已否证"
        verdict_en = "Refuted"

    results = {
        "experiment": "Page Replacement Policies: FIFO vs Clock vs LRU vs LFU",
        "seeds": SEEDS,
        "parameters": {"capacity": CAPACITY, "num_accesses": NUM_ACCESSES, "universe": UNIVERSE},
        "hypothesis": "H1: LRU and Clock outperform FIFO by >=5% and >=4% relative hit rate on Zipfian hot-set; H2: LFU beats LRU by >=10 percentage points on Cyclic Scan + Hot-Set workload.",
        "checks": {
            "H1_zipf_lru_clock_over_fifo": h1_pass,
            "H2_scan_lfu_over_lru_10pp": h2_pass,
            "zipf_lru_rel_gain_pct": round((lru_z - fifo_z) / max(fifo_z, 1e-6) * 100.0, 2),
            "zipf_clock_rel_gain_pct": round((clk_z - fifo_z) / max(fifo_z, 1e-6) * 100.0, 2),
            "scan_lfu_minus_lru_pp": round(lfu_s - lru_s, 2),
        },
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }

    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["FIFO", "Clock", "LRU", "LFU"]
    colors = ["#64748b", "#0284c7", "#2563eb", "#059669"]

    for ax, (wkey, wtitle) in zip(axes, [("zipf", "Zipfian Hot-Set (alpha=1.15)"), ("scan_hot", "Cyclic Scan (76>64) + 30% Hot-Set")]):
        means = [summary[wkey][n]["hit_rate_mean_pct"] for n in names]
        stds = [summary[wkey][n]["hit_rate_std_pct"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=10, fontweight="bold")
        ax.set_ylabel("Cache Hit Rate (%)", fontsize=10)
        ax.set_title(wtitle, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + 18)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for bar, m, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + 1.4, f"{m:.1f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"Page Replacement 12-Seed Benchmark (C={CAPACITY}, N={NUM_ACCESSES}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    # Deterministic trace check
    t = [1, 2, 3, 1, 4, 1, 2]
    assert math.isclose(sim_lru(t, 3), 2 / 7, rel_tol=1e-9)
    assert math.isclose(sim_fifo(t, 3), 1 / 7, rel_tol=1e-9)
    assert math.isclose(sim_clock(t, 3), 1 / 7, rel_tol=1e-9)
    assert math.isclose(sim_lfu(t, 3), 2 / 7, rel_tol=1e-9)
    print("[PASS] P11 page replacement self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P11 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
