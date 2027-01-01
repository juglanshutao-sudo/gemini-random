#!/usr/bin/env python3
"""Exploratory R&D (P15): Litwin Linear Hashing vs Extendible Hashing vs 2x Stop-the-World Chaining."""
import gc
import json
import math
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11}

def mix64(k):
    k = (k ^ (k >> 30)) * 0xbf58476d1ce4e5b9 & 0xffffffffffffffff
    k = (k ^ (k >> 27)) * 0x94d049bb133111eb & 0xffffffffffffffff
    return k ^ (k >> 31)

class LinearHashTable:
    def __init__(self, cap=8, max_load=0.80):
        self.cap = cap
        self.max_load = max_load
        self.level = 0
        self.split = 0
        self.n0 = 4
        self.buckets = [[] for _ in range(self.n0)]
        self.count = 0
    def _idx(self, h):
        m = self.n0 << self.level
        idx = h & (m - 1)
        if idx < self.split:
            idx = h & ((m << 1) - 1)
        return idx
    def insert(self, k):
        h = mix64(k)
        idx = self._idx(h)
        self.buckets[idx].append((h, k))
        self.count += 1
        if self.count / (len(self.buckets) * self.cap) > self.max_load:
            self._split_one()
    def _split_one(self):
        m = self.n0 << self.level
        old = self.buckets[self.split]
        self.buckets[self.split] = []
        self.buckets.append([])
        mask = (m << 1) - 1
        for h, k in old:
            self.buckets[h & mask].append((h, k))
        self.split += 1
        if self.split == m:
            self.level += 1
            self.split = 0
    def lookup_probes(self, k):
        h = mix64(k)
        b = self.buckets[self._idx(h)]
        for i, (_, kk) in enumerate(b, 1):
            if kk == k: return i
        return len(b)

class ExtendibleHashTable:
    def __init__(self, cap=8):
        self.cap = cap
        self.gd = 2
        self.dir = [[[], 2] for _ in range(1 << self.gd)]
    def insert(self, k):
        h = mix64(k)
        while True:
            idx = h & ((1 << self.gd) - 1)
            bucket = self.dir[idx]
            if len(bucket[0]) < self.cap:
                bucket[0].append((h, k))
                return
            ld = bucket[1]
            if ld == self.gd:
                self.dir = self.dir + self.dir
                self.gd += 1
            new_ld = ld + 1
            b0 = [[], new_ld]
            b1 = [[], new_ld]
            bit = 1 << ld
            base = idx & ((1 << ld) - 1)
            step = 1 << ld
            for i in range(base, len(self.dir), step):
                self.dir[i] = b1 if (i & bit) else b0
            for hh, kk in bucket[0]:
                (b1 if (hh & bit) else b0)[0].append((hh, kk))
    def lookup_probes(self, k):
        h = mix64(k)
        b = self.dir[h & ((1 << self.gd) - 1)][0]
        for i, (_, kk) in enumerate(b, 1):
            if kk == k: return i
        return len(b)

class Chaining2xTable:
    def __init__(self, cap=8, max_load=0.80):
        self.cap = cap
        self.max_load = max_load
        self.buckets = [[] for _ in range(4)]
        self.count = 0
    def insert(self, k):
        h = mix64(k)
        self.buckets[h & (len(self.buckets) - 1)].append((h, k))
        self.count += 1
        if self.count / (len(self.buckets) * self.cap) > self.max_load:
            new_n = len(self.buckets) * 2
            nb = [[] for _ in range(new_n)]
            mask = new_n - 1
            for b in self.buckets:
                for hh, kk in b:
                    nb[hh & mask].append((hh, kk))
            self.buckets = nb
    def lookup_probes(self, k):
        h = mix64(k)
        b = self.buckets[h & (len(self.buckets) - 1)]
        for i, (_, kk) in enumerate(b, 1):
            if kk == k: return i
        return len(b)

def run_seed(seed):
    rng = random.Random(seed)
    N = 10000
    keys = rng.sample(range(1, 10**9), N)
    qkeys = rng.sample(keys, 1000)

    def bench(cls):
        ht = cls()
        lats = []
        gc.collect()
        gc.disable()
        try:
            for k in keys:
                t0 = time.perf_counter_ns()
                ht.insert(k)
                lats.append((time.perf_counter_ns() - t0) / 1000.0)
        finally:
            gc.enable()
        lats.sort()
        p999 = lats[int(0.999 * N)]
        max_us = lats[-1]
        probes = sum(ht.lookup_probes(k) for k in qkeys) / len(qkeys)
        return {"p999_us": p999, "max_us": max_us, "avg_probes": probes}

    return {"linear": bench(LinearHashTable), "extendible": bench(ExtendibleHashTable), "chaining2x": bench(Chaining2xTable)}

def main():
    rows = [run_seed(s) for s in SEEDS]
    def avg(m, k): return sum(x[m][k] for x in rows) / len(rows)

    lh_p999, eh_p999, ch_p999 = avg("linear","p999_us"), avg("extendible","p999_us"), avg("chaining2x","p999_us")
    lh_max, eh_max, ch_max = avg("linear","max_us"), avg("extendible","max_us"), avg("chaining2x","max_us")
    lh_prb, eh_prb, ch_prb = avg("linear","avg_probes"), avg("extendible","avg_probes"), avg("chaining2x","avg_probes")

    p999_red = 1.0 - lh_p999 / ch_p999
    max_red = 1.0 - lh_max / ch_max
    probe_overhead = (lh_prb - eh_prb) / eh_prb
    t_p999 = paired_t([x["chaining2x"]["p999_us"] for x in rows], [x["linear"]["p999_us"] for x in rows])
    t_max = paired_t([x["chaining2x"]["max_us"] for x in rows], [x["linear"]["max_us"] for x in rows])
    t_probes = paired_t([x["linear"]["avg_probes"] for x in rows], [x["extendible"]["avg_probes"] for x in rows])

    # Hypothesis: Linear Hashing reduces P99.9 insert latency by >=70% vs 2x Chaining AND stays within +15% probes of Extendible
    tail_ok = p999_red >= 0.70 and t_p999["significant"]
    probe_ok = probe_overhead <= 0.15
    if tail_ok and probe_ok:
        verdict = "成立"
    elif (max_red >= 0.70 and t_max["significant"]) and probe_ok:
        verdict = "有条件成立"
    elif tail_ok or probe_ok:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "seeds": len(SEEDS),
        "p999_us": {"linear": round(lh_p999, 2), "extendible": round(eh_p999, 2), "chaining2x": round(ch_p999, 2)},
        "max_spike_us": {"linear": round(lh_max, 2), "extendible": round(eh_max, 2), "chaining2x": round(ch_max, 2)},
        "avg_probes": {"linear": round(lh_prb, 3), "extendible": round(eh_prb, 3), "chaining2x": round(ch_prb, 3)},
        "p999_reduction_vs_chaining2x": round(p999_red, 4),
        "max_spike_reduction_vs_chaining2x": round(max_red, 4),
        "probe_overhead_vs_extendible": round(probe_overhead, 4),
        "t_test_p999_ch_minus_lh": t_p999,
        "t_test_max_ch_minus_lh": t_max,
        "t_test_probes_lh_minus_eh": t_probes,
        "verdict": verdict
    }
    with open("linear-hashing-vs-extendible-chaining-rehash-lab--gem89l4--p15/results.json", "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=140)
    labels = ["Linear\nHashing", "Extendible\nHashing", "2x Chaining\nRehash"]
    colors = ["#10b981", "#6366f1", "#ef4444"]
    mvals = [lh_max, eh_max, ch_max]
    pvals = [lh_prb, eh_prb, ch_prb]
    b1 = axes[0].bar(labels, mvals, color=colors, width=0.52)
    axes[0].set_ylabel("Max Single-Insert Latency (µs)"); axes[0].set_title("Worst-Case Rehash Latency Spike (µs)", fontsize=11, fontweight="bold")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35); axes[0].set_ylim(0, max(mvals)*1.18)
    for b, v in zip(b1, mvals):
        axes[0].text(b.get_x()+b.get_width()/2, v + max(mvals)*0.02, f"{v:.0f} µs", ha="center", va="bottom", fontsize=9, fontweight="bold")
    b2 = axes[1].bar(labels, pvals, color=colors, width=0.52)
    axes[1].set_ylabel("Mean Lookup Probes"); axes[1].set_title("Lookup Probe Efficiency (B=8)", fontsize=11, fontweight="bold")
    axes[1].grid(axis="y", linestyle="--", alpha=0.35); axes[1].set_ylim(0, max(pvals)*1.22)
    for b, v in zip(b2, pvals):
        axes[1].text(b.get_x()+b.get_width()/2, v + max(pvals)*0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P15: Linear vs Extendible & 2x Chaining Hashing (12 Seeds) — Verdict: {en_v}", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig("linear-hashing-vs-extendible-chaining-rehash-lab--gem89l4--p15/benchmark_plot.png")
    plt.close()
    print("P15 DONE:", json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
