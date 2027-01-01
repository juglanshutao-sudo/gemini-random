#!/usr/bin/env python3
"""12-seed Exploratory Lab: Fenwick Tree (BIT) vs Iterative Segment Tree, Static Prefix Sum & Naive Array."""
import json, math, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [9131 + i for i in range(12)]
T_CRIT = 2.201

class FenwickBIT:
    def __init__(self, arr):
        self.n = len(arr)
        self.tree = [0] * (self.n + 1)
        for i, v in enumerate(arr, 1):
            self.tree[i] += v
            j = i + (i & -i)
            if j <= self.n:
                self.tree[j] += self.tree[i]
    def add(self, idx, delta):
        i = idx + 1
        n = self.n
        t = self.tree
        while i <= n:
            t[i] += delta
            i += i & -i
    def prefix(self, idx):
        s = 0
        i = idx + 1
        t = self.tree
        while i > 0:
            s += t[i]
            i -= i & -i
        return s
    def range_sum(self, l, r):
        return self.prefix(r) - (self.prefix(l - 1) if l > 0 else 0)

class IterSegTree:
    def __init__(self, arr):
        self.n = len(arr)
        self.t = [0] * (2 * self.n)
        self.t[self.n:] = arr
        for i in range(self.n - 1, 0, -1):
            self.t[i] = self.t[i << 1] + self.t[i << 1 | 1]
    def add(self, idx, delta):
        p = idx + self.n
        t = self.t
        t[p] += delta
        p >>= 1
        while p:
            t[p] = t[p << 1] + t[p << 1 | 1]
            p >>= 1
    def range_sum(self, l, r):
        res = 0
        l += self.n; r += self.n + 1
        t = self.t
        while l < r:
            if l & 1:
                res += t[l]; l += 1
            if r & 1:
                r -= 1; res += t[r]
            l >>= 1; r >>= 1
        return res

class PrefixRebuild:
    def __init__(self, arr):
        self.arr = list(arr)
        self.dirty = True
        self.pref = [0] * (len(arr) + 1)
    def _rebuild(self):
        acc = 0
        p = self.pref
        p[0] = 0
        for i, v in enumerate(self.arr, 1):
            acc += v
            p[i] = acc
        self.dirty = False
    def add(self, idx, delta):
        self.arr[idx] += delta
        self.dirty = True
    def range_sum(self, l, r):
        if self.dirty:
            self._rebuild()
        return self.pref[r + 1] - self.pref[l]

class NaiveArray:
    def __init__(self, arr):
        self.arr = list(arr)
    def add(self, idx, delta):
        self.arr[idx] += delta
    def range_sum(self, l, r):
        return sum(self.arr[l:r + 1])

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    deterministic = var <= 1e-18
    t_stat = 0.0 if deterministic and abs(m) <= 1e-18 else ((-1e9 if m < 0 else 1e9) if deterministic else m / math.sqrt(var / len(d)))
    return {"mean_diff": round(m, 4), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT}

def run_workload(cls, init_arr, ops):
    t0 = time.perf_counter()
    ds = cls(init_arr)
    checksum = 0
    for typ, a, b in ops:
        if typ == 0:
            ds.add(a, b)
        else:
            checksum ^= ds.range_sum(a, b)
    return (time.perf_counter() - t0) * 1000.0, checksum

def main():
    N, Q = 4096, 3000
    regimes = {"read_heavy_1pct": 0.01, "balanced_50pct": 0.50, "write_heavy_95pct": 0.95}
    algos = {"Fenwick_BIT": FenwickBIT, "Iter_SegTree": IterSegTree, "Prefix_Rebuild": PrefixRebuild, "Naive_Array": NaiveArray}
    times = {r: {a: [] for a in algos} for r in regimes}

    for s in SEEDS:
        rng = random.Random(s)
        init_arr = [rng.randint(-100, 100) for _ in range(N)]
        for rname, upd_p in regimes.items():
            ops = []
            for _ in range(Q):
                if rng.random() < upd_p:
                    ops.append((0, rng.randrange(N), rng.randint(-50, 50)))
                else:
                    l = rng.randrange(N); r = rng.randrange(N)
                    if l > r: l, r = r, l
                    ops.append((1, l, r))
            ref_chk = None
            for aname, cls in algos.items():
                dt, chk = run_workload(cls, init_arr, ops)
                if ref_chk is None:
                    ref_chk = chk
                else:
                    assert chk == ref_chk, f"Checksum mismatch in {aname}!"
                times[rname][aname].append(dt)

    summary = {}
    for rname in regimes:
        summary[rname] = {}
        for a in algos:
            vals = times[rname][a]
            m = sum(vals) / len(vals)
            sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
            summary[rname][a] = {"mean_ms": round(m, 3), "std_ms": round(sd, 3)}

    tests = {
        "balanced_bit_vs_segtree": paired_t(times["balanced_50pct"]["Fenwick_BIT"], times["balanced_50pct"]["Iter_SegTree"]),
        "balanced_bit_vs_prefix": paired_t(times["balanced_50pct"]["Fenwick_BIT"], times["balanced_50pct"]["Prefix_Rebuild"]),
        "balanced_bit_vs_naive": paired_t(times["balanced_50pct"]["Fenwick_BIT"], times["balanced_50pct"]["Naive_Array"]),
        "write_bit_vs_naive": paired_t(times["write_heavy_95pct"]["Fenwick_BIT"], times["write_heavy_95pct"]["Naive_Array"]),
        "read_bit_vs_segtree": paired_t(times["read_heavy_1pct"]["Fenwick_BIT"], times["read_heavy_1pct"]["Iter_SegTree"]),
    }

    beats_all_bal = all(
        summary["balanced_50pct"]["Fenwick_BIT"]["mean_ms"] < summary["balanced_50pct"][b]["mean_ms"]
        for b in ("Iter_SegTree", "Prefix_Rebuild", "Naive_Array")
    )
    beats_all_regimes = all(
        all(summary[r]["Fenwick_BIT"]["mean_ms"] < summary[r][b]["mean_ms"] for b in ("Iter_SegTree", "Prefix_Rebuild", "Naive_Array"))
        for r in regimes
    )
    if beats_all_regimes:
        verdict = "成立"
    elif beats_all_bal:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    res = {"seeds": len(SEEDS), "N": N, "Q": Q, "verdict": verdict, "summary": summary, "paired_t_tests": tests}
    Path(__file__).with_name("results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(10.5, 5.0), dpi=140)
    r_keys = list(regimes.keys())
    r_labels = ["Read-Heavy (1% Upd)", "Balanced (50% Upd)", "Write-Heavy (95% Upd)"]
    a_keys = list(algos.keys())
    a_labels = ["Fenwick BIT", "Iter SegTree", "Prefix Rebuild", "Naive Array"]
    cols = ["#16a34a", "#2563eb", "#f59e0b", "#dc2626"]
    width = 0.19
    for j, (ak, al, col) in enumerate(zip(a_keys, a_labels, cols)):
        xs = [i + (j - 1.5) * width for i in range(len(r_keys))]
        ys = [summary[rk][ak]["mean_ms"] for rk in r_keys]
        ax.bar(xs, ys, width=width, label=al, color=col)
        for xv, yv in zip(xs, ys):
            ax.text(xv, yv * 1.08, f"{yv:.1f}", ha="center", va="bottom", fontsize=7.5)
    ax.set_yscale("log")
    ax.set_xticks(range(len(r_keys))); ax.set_xticklabels(r_labels, fontsize=9.5)
    ax.set_ylabel("Total Workload Time (ms, log scale, lower is better)")
    ax.set_title(f"P13 Dynamic Range Sum: Fenwick BIT vs Baselines (N={N}, Q={Q}, 12 Seeds)")
    ax.set_ylim(0.5, max(summary[rk][ak]["mean_ms"] for rk in r_keys for ak in a_keys) * 2.4)
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"))
    plt.close(fig)
    print("P13 DONE:", verdict, json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    main()
