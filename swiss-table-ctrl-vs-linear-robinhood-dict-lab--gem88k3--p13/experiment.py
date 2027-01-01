#!/usr/bin/env python3
"""Exploratory R&D: SwissTable H2 Control-Byte Group Probing vs Linear, Robin Hood & Chaining."""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8801, 8813))
T_CRIT_11 = 2.201


def splitmix64(x: int) -> int:
    x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return x ^ (x >> 31)


class SwissTableSim:
    """16-slot group probing with 7-bit H2 metadata control bytes, DELETED tombstones, and full-table guard."""
    EMPTY = 0x80
    DELETED = 0xFE
    GROUP_SIZE = 16

    def __init__(self, cap: int):
        assert cap % self.GROUP_SIZE == 0
        self.cap = cap
        self.mask = cap - 1
        self.num_groups = cap // self.GROUP_SIZE
        self.ctrl = bytearray([self.EMPTY] * cap)
        self.keys = [None] * cap
        self.vals = [None] * cap
        self.key_eqs = 0

    def insert(self, k: int, v: int):
        h = splitmix64(k)
        h1 = (h >> 7) & self.mask
        h2 = h & 0x7F
        g = (h1 // self.GROUP_SIZE) * self.GROUP_SIZE
        first_deleted = -1
        for _ in range(self.num_groups):
            for offset in range(self.GROUP_SIZE):
                idx = (g + offset) & self.mask
                c = self.ctrl[idx]
                if c == h2 and self.keys[idx] == k:
                    self.vals[idx] = v
                    return
                if c == self.DELETED and first_deleted == -1:
                    first_deleted = idx
                elif c == self.EMPTY:
                    target = first_deleted if first_deleted != -1 else idx
                    self.ctrl[target] = h2
                    self.keys[target] = k
                    self.vals[target] = v
                    return
            g = (g + self.GROUP_SIZE) & self.mask
        if first_deleted != -1:
            self.ctrl[first_deleted] = h2
            self.keys[first_deleted] = k
            self.vals[first_deleted] = v
            return
        raise RuntimeError("SwissTableSim is full")

    def delete(self, k: int) -> bool:
        h = splitmix64(k)
        h1 = (h >> 7) & self.mask
        h2 = h & 0x7F
        g = (h1 // self.GROUP_SIZE) * self.GROUP_SIZE
        for _ in range(self.num_groups):
            has_empty = False
            for offset in range(self.GROUP_SIZE):
                idx = (g + offset) & self.mask
                c = self.ctrl[idx]
                if c == h2 and self.keys[idx] == k:
                    self.ctrl[idx] = self.DELETED
                    self.keys[idx] = None
                    self.vals[idx] = None
                    return True
                if c == self.EMPTY:
                    has_empty = True
            if has_empty:
                return False
            g = (g + self.GROUP_SIZE) & self.mask
        return False

    def get(self, k: int):
        h = splitmix64(k)
        h1 = (h >> 7) & self.mask
        h2 = h & 0x7F
        g = (h1 // self.GROUP_SIZE) * self.GROUP_SIZE
        ctrl = self.ctrl
        keys = self.keys
        for _ in range(self.num_groups):
            has_empty = False
            for offset in range(self.GROUP_SIZE):
                idx = (g + offset) & self.mask
                c = ctrl[idx]
                if c == h2:
                    self.key_eqs += 1
                    if keys[idx] == k:
                        return self.vals[idx]
                elif c == self.EMPTY:
                    has_empty = True
            if has_empty:
                return None
            g = (g + self.GROUP_SIZE) & self.mask
        return None


class LinearProbingTable:
    def __init__(self, cap: int):
        self.cap = cap
        self.mask = cap - 1
        self.keys = [None] * cap
        self.vals = [None] * cap
        self.key_eqs = 0

    def insert(self, k: int, v: int):
        idx = splitmix64(k) & self.mask
        while self.keys[idx] is not None and self.keys[idx] != k:
            idx = (idx + 1) & self.mask
        self.keys[idx] = k; self.vals[idx] = v

    def get(self, k: int):
        idx = splitmix64(k) & self.mask
        keys = self.keys
        while keys[idx] is not None:
            self.key_eqs += 1
            if keys[idx] == k:
                return self.vals[idx]
            idx = (idx + 1) & self.mask
        return None


class RobinHoodTable:
    def __init__(self, cap: int):
        self.cap = cap
        self.mask = cap - 1
        self.keys = [None] * cap
        self.vals = [None] * cap
        self.psl = [0] * cap
        self.key_eqs = 0

    def insert(self, k: int, v: int):
        idx = splitmix64(k) & self.mask
        dist = 0
        while True:
            if self.keys[idx] is None:
                self.keys[idx] = k; self.vals[idx] = v; self.psl[idx] = dist
                return
            if self.keys[idx] == k:
                self.vals[idx] = v; return
            if dist > self.psl[idx]:
                self.keys[idx], k = k, self.keys[idx]
                self.vals[idx], v = v, self.vals[idx]
                self.psl[idx], dist = dist, self.psl[idx]
            idx = (idx + 1) & self.mask
            dist += 1

    def get(self, k: int):
        idx = splitmix64(k) & self.mask
        dist = 0
        keys = self.keys; psl = self.psl
        while keys[idx] is not None:
            if dist > psl[idx]:
                return None
            self.key_eqs += 1
            if keys[idx] == k:
                return self.vals[idx]
            idx = (idx + 1) & self.mask
            dist += 1
        return None


class ChainingTable:
    def __init__(self, cap: int):
        self.cap = cap
        self.mask = cap - 1
        self.buckets = [[] for _ in range(cap)]
        self.key_eqs = 0

    def insert(self, k: int, v: int):
        b = self.buckets[splitmix64(k) & self.mask]
        for i, (ek, _) in enumerate(b):
            if ek == k:
                b[i] = (k, v); return
        b.append((k, v))

    def get(self, k: int):
        b = self.buckets[splitmix64(k) & self.mask]
        for ek, ev in b:
            self.key_eqs += 1
            if ek == k:
                return ev
        return None


def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return mean_d, t_val, abs(mean_d) > 1e-18
    t_val = mean_d / (math.sqrt(var_d) / math.sqrt(n))
    return mean_d, t_val, abs(t_val) > T_CRIT_11


def run():
    # Sanity test for DELETED tombstone reuse & full-table RuntimeError guard
    small = SwissTableSim(16)
    for i in range(16):
        small.insert(i, i * 10)
    try:
        small.insert(999, 999)
        raise AssertionError("Expected RuntimeError on full SwissTableSim")
    except RuntimeError:
        pass
    assert small.delete(5) and small.get(5) is None
    small.insert(999, 9990)
    assert small.get(999) == 9990

    cap = 4096
    loads = [0.50, 0.75, 0.85]
    summary = {}
    for alpha in loads:
        n_keys = int(cap * alpha)
        eq_sw, eq_rh, eq_lp, eq_ch = [], [], [], []
        ms_sw, ms_rh, ms_lp, ms_ch = [], [], [], []
        for s in SEEDS:
            rng = random.Random(s * 101 + int(alpha * 100))
            present = rng.sample(range(1, 200000), n_keys)
            present_set = set(present)
            misses = []
            while len(misses) < 1000:
                cand = rng.randint(200001, 500000)
                if cand not in present_set:
                    misses.append(cand)
            queries = rng.sample(present, 1000) + misses  # 50% hit, 50% miss

            tables = {
                "swiss": SwissTableSim(cap),
                "robinhood": RobinHoodTable(cap),
                "linear": LinearProbingTable(cap),
                "chaining": ChainingTable(cap),
            }
            for t in tables.values():
                for k in present:
                    t.insert(k, k ^ 0x5A5A)

            res = {}
            for name, t in tables.items():
                t0 = time.perf_counter()
                for q in queries:
                    val = t.get(q)
                    if q in present_set:
                        assert val == (q ^ 0x5A5A), f"{name} hit mismatch"
                    else:
                        assert val is None, f"{name} miss mismatch"
                t1 = time.perf_counter()
                res[name] = (t.key_eqs / len(queries), (t1 - t0) * 1000.0)

            eq_sw.append(res["swiss"][0]); ms_sw.append(res["swiss"][1])
            eq_rh.append(res["robinhood"][0]); ms_rh.append(res["robinhood"][1])
            eq_lp.append(res["linear"][0]); ms_lp.append(res["linear"][1])
            eq_ch.append(res["chaining"][0]); ms_ch.append(res["chaining"][1])

        d_sl, t_sl, sig_sl = paired_t(eq_lp, eq_sw)
        d_sr, t_sr, sig_sr = paired_t(eq_rh, eq_sw)
        d_tm, t_tm, sig_tm = paired_t(ms_sw, ms_lp)  # positive means swiss slower in pure Python
        summary[f"alpha_{int(alpha * 100)}"] = {
            "load_factor": alpha,
            "swiss_key_eq": round(sum(eq_sw) / len(SEEDS), 3),
            "robinhood_key_eq": round(sum(eq_rh) / len(SEEDS), 3),
            "linear_key_eq": round(sum(eq_lp) / len(SEEDS), 3),
            "chaining_key_eq": round(sum(eq_ch) / len(SEEDS), 3),
            "swiss_vs_linear_eq_reduction_pct": round((1 - sum(eq_sw) / sum(eq_lp)) * 100, 2),
            "paired_t_linear_minus_swiss_eq": round(t_sl, 3),
            "paired_t_rh_minus_swiss_eq": round(t_sr, 3),
            "swiss_beats_linear_eq_sig": bool(sig_sl and d_sl > 0),
            "swiss_beats_rh_eq_sig": bool(sig_sr and d_sr > 0),
            "swiss_ms": round(sum(ms_sw) / len(SEEDS), 3),
            "robinhood_ms": round(sum(ms_rh) / len(SEEDS), 3),
            "linear_ms": round(sum(ms_lp) / len(SEEDS), 3),
            "chaining_ms": round(sum(ms_ch) / len(SEEDS), 3),
            "paired_t_swiss_minus_linear_ms": round(t_tm, 3),
            "swiss_slower_in_python_sig": bool(sig_tm and d_tm > 0),
        }

    eq_win_all = all(v["swiss_beats_linear_eq_sig"] and v["swiss_beats_rh_eq_sig"] for v in summary.values())
    py_slower = any(v["swiss_slower_in_python_sig"] for v in summary.values())
    verdict = "有条件成立" if (eq_win_all and py_slower) else ("成立" if eq_win_all else "部分成立")

    out = {"seeds": SEEDS, "df": len(SEEDS) - 1, "t_crit_05": T_CRIT_11, "correctness_rate": 1.0, "verdict": verdict, "loads": summary}
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    lkeys = ["alpha_50", "alpha_75", "alpha_85"]
    xlabels = ["α = 0.50", "α = 0.75", "α = 0.85"]
    x = [0, 1, 2]; w = 0.2
    axes[0].bar([i - 1.5*w for i in x], [summary[k]["swiss_key_eq"] for k in lkeys], width=w, label="SwissTable H2", color="#2563eb")
    axes[0].bar([i - 0.5*w for i in x], [summary[k]["robinhood_key_eq"] for k in lkeys], width=w, label="Robin Hood", color="#7c3aed")
    axes[0].bar([i + 0.5*w for i in x], [summary[k]["linear_key_eq"] for k in lkeys], width=w, label="Linear Probing", color="#f97316")
    axes[0].bar([i + 1.5*w for i in x], [summary[k]["chaining_key_eq"] for k in lkeys], width=w, label="Chaining", color="#16a34a")
    axes[0].set_title("Full Key Comparisons / Query (Lower = Better)")
    axes[0].set_xticks(x); axes[0].set_xticklabels(xlabels)
    axes[0].set_ylabel("Mean Key-Eq / Query")
    axes[0].legend(fontsize=7.5); axes[0].grid(axis="y", alpha=0.25)

    reds = [summary[k]["swiss_vs_linear_eq_reduction_pct"] for k in lkeys]
    bars = axes[1].bar(x, reds, width=0.5, color="#0284c7")
    for b, val, k in zip(bars, reds, lkeys):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 1.2, f"-{val:.1f}%\nt={summary[k]['paired_t_linear_minus_swiss_eq']:.1f}", ha="center", fontsize=8)
    axes[1].set_title("SwissTable vs Linear Key-Eq Reduction (%)")
    axes[1].set_xticks(x); axes[1].set_xticklabels(xlabels)
    axes[1].set_ylim(0, max(reds) * 1.28)
    axes[1].set_ylabel("Reduction (%)"); axes[1].grid(axis="y", alpha=0.25)

    axes[2].bar([i - 1.5*w for i in x], [summary[k]["swiss_ms"] for k in lkeys], width=w, label="SwissTable (No SIMD)", color="#2563eb")
    axes[2].bar([i - 0.5*w for i in x], [summary[k]["robinhood_ms"] for k in lkeys], width=w, label="Robin Hood", color="#7c3aed")
    axes[2].bar([i + 0.5*w for i in x], [summary[k]["linear_ms"] for k in lkeys], width=w, label="Linear Probing", color="#f97316")
    axes[2].bar([i + 1.5*w for i in x], [summary[k]["chaining_ms"] for k in lkeys], width=w, label="Chaining", color="#16a34a")
    axes[2].set_title("Pure-Python Wall-Clock Time (2k Queries, ms)")
    axes[2].set_xticks(x); axes[2].set_xticklabels(xlabels)
    axes[2].set_ylabel("Mean Time (ms)"); axes[2].legend(fontsize=7.5); axes[2].grid(axis="y", alpha=0.25)

    fig.suptitle(f"P13: SwissTable H2 Control-Byte Probing vs Baselines (12 Seeds, Verdict: {'Confirmed' if verdict=='成立' else ('Conditionally Confirmed' if verdict=='有条件成立' else ('Partially Confirmed' if verdict=='部分成立' else 'Refuted'))})", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(base, "benchmark_plot.png"))
    plt.close(fig)
    print(f"P13 DONE | Verdict={verdict} | " + " | ".join(
        f"{k}: sw_eq={v['swiss_key_eq']} lp_eq={v['linear_key_eq']} sw_ms={v['swiss_ms']} lp_ms={v['linear_ms']}"
        for k, v in summary.items()
    ))


if __name__ == "__main__":
    run()
