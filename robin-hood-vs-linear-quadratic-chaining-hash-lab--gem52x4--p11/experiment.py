#!/usr/bin/env python3
"""Exploratory R&D (P11): Robin Hood Hashing vs Linear Probing, Quadratic Probing, Separate Chaining.
12 seeds, 3 regimes, paired t-tests (df=11, t_crit=2.201).
"""
import json, math, os, random
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
T_CRIT = 2.201

def mix64(x):
    x = ((x ^ (x >> 30)) * 0xbf58476d1ce4e5b9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94d049bb133111eb) & 0xFFFFFFFFFFFFFFFF
    return x ^ (x >> 31)

class RobinHoodTable:
    def __init__(self, cap):
        self.cap = cap
        self.mask = cap - 1
        self.keys = [None] * cap
        self.psl = [0] * cap
    def insert(self, k):
        idx = mix64(k) & self.mask
        dist = 0
        probes = 0
        cur_k = k
        while True:
            probes += 1
            if self.keys[idx] is None:
                self.keys[idx] = cur_k
                self.psl[idx] = dist
                return probes
            if self.keys[idx] == cur_k:
                return probes
            if self.psl[idx] < dist:
                cur_k, self.keys[idx] = self.keys[idx], cur_k
                dist, self.psl[idx] = self.psl[idx], dist
            idx = (idx + 1) & self.mask
            dist += 1
    def lookup(self, k):
        idx = mix64(k) & self.mask
        dist = 0
        probes = 0
        while True:
            probes += 1
            slot_k = self.keys[idx]
            if slot_k is None or self.psl[idx] < dist:
                return False, probes
            if slot_k == k:
                return True, probes
            idx = (idx + 1) & self.mask
            dist += 1

class LinearProbingTable:
    def __init__(self, cap):
        self.cap = cap
        self.mask = cap - 1
        self.keys = [None] * cap
    def insert(self, k):
        idx = mix64(k) & self.mask
        probes = 0
        while True:
            probes += 1
            if self.keys[idx] is None or self.keys[idx] == k:
                self.keys[idx] = k
                return probes
            idx = (idx + 1) & self.mask
    def lookup(self, k):
        idx = mix64(k) & self.mask
        probes = 0
        while True:
            probes += 1
            if self.keys[idx] is None:
                return False, probes
            if self.keys[idx] == k:
                return True, probes
            idx = (idx + 1) & self.mask

class QuadraticProbingTable:
    # Triangular numbers i*(i+1)//2 visit all 2^m slots uniquely
    def __init__(self, cap):
        self.cap = cap
        self.mask = cap - 1
        self.keys = [None] * cap
    def insert(self, k):
        base = mix64(k) & self.mask
        step = 0
        probes = 0
        while True:
            probes += 1
            idx = (base + (step * (step + 1) // 2)) & self.mask
            if self.keys[idx] is None or self.keys[idx] == k:
                self.keys[idx] = k
                return probes
            step += 1
    def lookup(self, k):
        base = mix64(k) & self.mask
        step = 0
        probes = 0
        while True:
            probes += 1
            idx = (base + (step * (step + 1) // 2)) & self.mask
            if self.keys[idx] is None:
                return False, probes
            if self.keys[idx] == k:
                return True, probes
            step += 1

class ChainingTable:
    def __init__(self, cap):
        self.cap = cap
        self.mask = cap - 1
        self.buckets = [[] for _ in range(cap)]
    def insert(self, k):
        b = self.buckets[mix64(k) & self.mask]
        probes = 1
        for x in b:
            probes += 1
            if x == k:
                return probes
        b.append(k)
        return probes
    def lookup(self, k):
        b = self.buckets[mix64(k) & self.mask]
        if not b:
            return False, 1
        probes = 0
        for x in b:
            probes += 1
            if x == k:
                return True, probes
        return False, probes

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    if sd < 1e-12:
        return 0.0
    return mean / (sd / math.sqrt(len(d)))

def run_regime(name, cap, load_factor, query_mode, seed):
    rng = random.Random(seed)
    n = int(cap * load_factor)
    keys = rng.sample(range(1, 10**7), n)
    miss_keys = [k + 10**7 for k in rng.sample(range(1, 10**7), 2000)]
    hit_keys = [keys[rng.randrange(n)] for _ in range(2000)]
    tables = {
        "RobinHood": RobinHoodTable(cap),
        "Linear": LinearProbingTable(cap),
        "Quadratic": QuadraticProbingTable(cap),
        "Chaining": ChainingTable(cap),
    }
    res = {}
    for mname, tbl in tables.items():
        for k in keys:
            tbl.insert(k)
        if query_mode == "p99_hit":
            ps = []
            for k in hit_keys:
                found, pr = tbl.lookup(k)
                assert found
                ps.append(pr)
            res[mname] = float(np.percentile(ps, 99))
        elif query_mode == "mean_miss":
            ps = []
            for k in miss_keys:
                found, pr = tbl.lookup(k)
                assert not found
                ps.append(pr)
            res[mname] = float(np.mean(ps))
        else:
            # Moderate load 0.50: mean hit probes
            ps = []
            for k in hit_keys:
                found, pr = tbl.lookup(k)
                assert found
                ps.append(pr)
            res[mname] = float(np.mean(ps))
    return res

def main():
    regimes = [
        ("R1_HighLoad0.90_P99Hit", 4096, 0.90, "p99_hit"),
        ("R2_HighLoad0.85_MissProbes", 4096, 0.85, "mean_miss"),
        ("R3_ModLoad0.50_MeanHit", 4096, 0.50, "mean_hit"),
    ]
    methods = ["RobinHood", "Linear", "Quadratic", "Chaining"]
    summary = {}
    for rname, cap, lf, qm in regimes:
        per_m = {m: [] for m in methods}
        for s in SEEDS:
            out = run_regime(rname, cap, lf, qm, s)
            for m in methods:
                per_m[m].append(out[m])
        summary[rname] = {
            "means": {m: float(np.mean(per_m[m])) for m in methods},
            "stds": {m: float(np.std(per_m[m], ddof=1)) for m in methods},
            "t_rh_vs_linear": paired_t(per_m["RobinHood"], per_m["Linear"]),
            "t_rh_vs_quad": paired_t(per_m["RobinHood"], per_m["Quadratic"]),
            "t_rh_vs_chain": paired_t(per_m["RobinHood"], per_m["Chaining"]),
        }
        print(f"=== {rname} ===")
        for m in methods:
            print(f"  {m:10s}: {summary[rname]['means'][m]:.3f} +- {summary[rname]['stds'][m]:.3f}")
        print(f"  t(RH-Lin)={summary[rname]['t_rh_vs_linear']:.3f}  t(RH-Quad)={summary[rname]['t_rh_vs_quad']:.3f}  t(RH-Chain)={summary[rname]['t_rh_vs_chain']:.3f}")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w") as f:
        json.dump(summary, f, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=140)
    colors = ["#2ea043", "#58a6ff", "#d29922", "#a371f7"]
    titles = [
        "R1: Load=0.90\nP99 Hit Probe Length (lower better)",
        "R2: Load=0.85\nMean Unsuccessful Probes (lower better)",
        "R3: Load=0.50\nMean Hit Probes (lower better)",
    ]
    for ax, (rname, _, _, _), ttl in zip(axes, regimes, titles):
        means = [summary[rname]["means"][m] for m in methods]
        stds = [summary[rname]["stds"][m] for m in methods]
        bars = ax.bar(methods, means, yerr=stds, capsize=4, color=colors, edgecolor="#111")
        ax.set_title(ttl, fontsize=10, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.18)
        for b, val, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width()/2, val + sd + ymax * 0.025, f"{val:.2f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle("P11: Robin Hood vs Linear, Quadratic & Chaining (12 Seeds, Cap=4096)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close()

if __name__ == "__main__":
    main()
