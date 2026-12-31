#!/usr/bin/env python3
"""Exploratory R&D (P15): S3-FIFO (SOSP 2023) vs LRU, LFU-Aging & CLOCK Cache Eviction.
12 seeds, 3 workload regimes, cache capacity C=128, paired t-tests (df=11) on miss ratio.
"""
import json, math, os
from collections import OrderedDict, deque
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
CAP = 128

def sim_lru(trace, cap):
    od = OrderedDict()
    misses = 0
    for k in trace:
        if k in od:
            od.move_to_end(k)
        else:
            misses += 1
            if len(od) >= cap:
                od.popitem(last=False)
            od[k] = True
    assert len(od) <= cap
    return misses / len(trace)

def sim_clock(trace, cap):
    slots = []
    pos = {}
    ref = []
    hand = 0
    misses = 0
    for k in trace:
        if k in pos:
            ref[pos[k]] = 1
        else:
            misses += 1
            if len(slots) < cap:
                pos[k] = len(slots)
                slots.append(k)
                ref.append(1)
            else:
                while ref[hand] == 1:
                    ref[hand] = 0
                    hand = (hand + 1) % cap
                old = slots[hand]
                del pos[old]
                slots[hand] = k
                ref[hand] = 1
                pos[k] = hand
                hand = (hand + 1) % cap
    assert len(slots) <= cap
    return misses / len(trace)

def sim_lfu_aging(trace, cap):
    freq = {}
    order = OrderedDict()
    misses = 0
    for idx, k in enumerate(trace):
        if idx > 0 and idx % 500 == 0:
            for fk in list(freq.keys()):
                freq[fk] = freq[fk] >> 1
        if k in order:
            freq[k] += 1
            order.move_to_end(k)
        else:
            misses += 1
            if len(order) >= cap:
                # Evict minimum frequency, LRU tie-break
                victim = min(order.keys(), key=lambda x: freq[x])
                del order[victim]
                del freq[victim]
            order[k] = True
            freq[k] = 1
    assert len(order) <= cap
    return misses / len(trace)

def sim_s3fifo(trace, cap):
    # S3-FIFO (Yang et al., SOSP 2023): Small FIFO (10% cap), Main FIFO (90% cap), Ghost queue (90% cap)
    s_cap = max(1, int(round(cap * 0.10)))
    m_cap = cap - s_cap
    g_cap = m_cap
    small = deque()
    main = deque()
    ghost = OrderedDict()
    in_small = {}  # key -> freq (capped at 3)
    in_main = {}   # key -> freq (capped at 3)
    misses = 0

    def evict_main():
        while main:
            k = main.popleft()
            f = in_main[k]
            if f > 0:
                in_main[k] = f - 1
                main.append(k)
            else:
                del in_main[k]
                return

    def evict_small():
        while small:
            k = small.popleft()
            f = in_small.pop(k)
            if f > 0:
                if len(in_main) >= m_cap:
                    evict_main()
                main.append(k)
                in_main[k] = 0
                return
            else:
                if k in ghost:
                    ghost.move_to_end(k)
                else:
                    ghost[k] = True
                    if len(ghost) > g_cap:
                        ghost.popitem(last=False)
                return

    for k in trace:
        if k in in_small:
            in_small[k] = min(3, in_small[k] + 1)
        elif k in in_main:
            in_main[k] = min(3, in_main[k] + 1)
        else:
            misses += 1
            if k in ghost:
                del ghost[k]
                if len(in_main) >= m_cap:
                    evict_main()
                main.append(k)
                in_main[k] = 0
            else:
                if len(in_small) >= s_cap:
                    evict_small()
                small.append(k)
                in_small[k] = 0
        assert len(in_small) + len(in_main) <= cap
    return misses / len(trace)

def gen_trace(name, seed):
    rng = np.random.default_rng(seed)
    n = 8000
    if name == "R1_ScanHeavy_Zipf":
        # 60% hot Zipf keys (0..999) interleaved with 40% one-hit-wonder sequential scan bursts
        trace = []
        scan_id = 100000
        zipf_keys = rng.zipf(1.25, size=n) % 1000
        for i in range(n):
            if (i % 500) >= 300:
                trace.append(scan_id)
                scan_id += 1
            else:
                trace.append(int(zipf_keys[i]))
        return trace
    elif name == "R2_PhaseShift_Recency":
        # Sharp working-set shift every 1,000 requests: 100 active keys per phase (fits in CAP=128)
        trace = []
        for phase in range(8):
            base = phase * 200
            keys = rng.integers(base, base + 100, size=1000)
            trace.extend(int(k) for k in keys)
        return trace
    else:
        # Stationary Zipf alpha=1.15 over 1500 keys
        return [int(k) for k in (rng.zipf(1.15, size=n) % 1500)]

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = float(np.std(d, ddof=1))
    return 0.0 if sd < 1e-12 else float(np.mean(d)) / (sd / math.sqrt(len(d)))

def main():
    regimes = ["R1_ScanHeavy_Zipf", "R2_PhaseShift_Recency", "R3_Stationary_Zipf"]
    methods = [("S3-FIFO", sim_s3fifo), ("LRU", sim_lru), ("LFU-Aging", sim_lfu_aging), ("CLOCK", sim_clock)]
    summary = {}
    for rname in regimes:
        per_m = {m: [] for m, _ in methods}
        for s in SEEDS:
            tr = gen_trace(rname, s)
            for m, fn in methods:
                per_m[m].append(fn(tr, CAP))
        summary[rname] = {
            "means": {m: float(np.mean(per_m[m])) for m, _ in methods},
            "stds": {m: float(np.std(per_m[m], ddof=1)) for m, _ in methods},
            "t_s3_vs_lru": paired_t(per_m["S3-FIFO"], per_m["LRU"]),
            "t_s3_vs_lfu": paired_t(per_m["S3-FIFO"], per_m["LFU-Aging"]),
            "t_s3_vs_clk": paired_t(per_m["S3-FIFO"], per_m["CLOCK"]),
        }
        print(f"=== {rname} ===")
        for m, _ in methods:
            print(f"  {m:10s}: {summary[rname]['means'][m]*100:.2f}% +- {summary[rname]['stds'][m]*100:.2f}%")
        print(f"  t(S3-LRU)={summary[rname]['t_s3_vs_lru']:.3f}  t(S3-LFU)={summary[rname]['t_s3_vs_lfu']:.3f}  t(S3-CLK)={summary[rname]['t_s3_vs_clk']:.3f}")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=140)
    mnames = [m for m, _ in methods]
    colors = ["#2ea043", "#58a6ff", "#d29922", "#a371f7"]
    for ax, rname in zip(axes, regimes):
        means = [summary[rname]["means"][m]*100 for m in mnames]
        stds = [summary[rname]["stds"][m]*100 for m in mnames]
        bars = ax.bar(mnames, means, yerr=stds, capsize=4, color=colors, edgecolor="#111")
        ax.set_title(f"{rname}\nMiss Ratio % (lower better)", fontsize=9.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for b, v in zip(bars, means):
            ax.text(b.get_x() + b.get_width()/2, v + max(stds)*0.2 + 0.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P15: S3-FIFO vs LRU, LFU-Aging & CLOCK Cache Eviction (12 Seeds, Cap={CAP})", fontsize=11.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close()

if __name__ == "__main__":
    main()
