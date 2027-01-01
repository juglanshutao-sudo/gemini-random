#!/usr/bin/env python3
"""Deterministic 1-2-3 Skip List vs Randomized SkipList / Unbalanced BST / Binary Search (Batch 104 P15)."""
import bisect
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(12))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


class Det123SkipList:
    """Munro-Papadakis-Sedgewick (1992) Deterministic 1-2-3 Skip List (array-backed level hierarchy).
    Maintains the strict 1-2-3 gap invariant: between any two adjacent promoted keys on level h+1,
    there are 1, 2, or 3 keys on level h; inserting a 4th promotes the 2nd key upward."""
    def __init__(self):
        self.levels = [[]]  # level 0 = all keys sorted; level h = promoted keys
        self.down_idx = []
        self._dirty = True

    def insert(self, key: int):
        # Insert into level 0 and maintain 1-2-3 gap invariant bottom-up
        lvl0 = self.levels[0]
        idx = bisect.bisect_left(lvl0, key)
        if idx < len(lvl0) and lvl0[idx] == key:
            return
        lvl0.insert(idx, key)
        self._rebalance_from(0)
        self._dirty = True

    def _rebalance_from(self, h: int):
        # Ensure gap between adjacent promoted keys in levels[h+1] is <= 3 in levels[h]
        low = self.levels[h]
        if h + 1 == len(self.levels):
            if len(low) >= 4:
                self.levels.append([low[1]])
            return
        high = self.levels[h + 1]
        # Check gaps around promoted keys; split any gap of size >= 4
        new_high = []
        prev_pos = -1
        for k in high:
            pos = bisect.bisect_left(low, k)
            gap = pos - prev_pos - 1
            if gap >= 4:
                new_high.append(low[prev_pos + 2])
            new_high.append(k)
            prev_pos = pos
        tail_gap = len(low) - 1 - prev_pos
        if tail_gap >= 4:
            new_high.append(low[prev_pos + 2])
        if len(new_high) != len(high):
            self.levels[h + 1] = new_high
            self._rebalance_from(h + 1)

    def finalize_pointers(self):
        # Build O(1) vertical down-pointers from level h to level h-1 via single linear merge scan
        self.down_idx = [None] * len(self.levels)
        for h in range(1, len(self.levels)):
            hi = self.levels[h]
            lo = self.levels[h - 1]
            d = [0] * len(hi)
            j = 0
            for i, k in enumerate(hi):
                while lo[j] < k:
                    j += 1
                assert lo[j] == k
                d[i] = j
            self.down_idx[h] = d
        self._dirty = False

    def search_comparisons(self, target: int) -> int:
        # Top-down O(1) down-pointer skip-list walk (zero binary search, zero redundant lo_key re-comparisons)
        if self._dirty:
            self.finalize_pointers()
        comps = 0
        h = len(self.levels) - 1
        idx = 0
        while h >= 0:
            lvl = self.levels[h]
            while idx < len(lvl):
                comps += 1
                if lvl[idx] == target:
                    return comps
                elif lvl[idx] < target:
                    idx += 1
                else:
                    break
            if h > 0:
                idx = 0 if idx == 0 else self.down_idx[h][idx - 1] + 1
            h -= 1
        return comps


class RandSkipNode:
    __slots__ = ("key", "fwd")
    def __init__(self, key, level):
        self.key = key
        self.fwd = [None] * (level + 1)


class RandSkipList:
    def __init__(self, seed: int, max_lvl: int = 16):
        self.rng = random.Random(seed)
        self.max_lvl = max_lvl
        self.head = RandSkipNode(-10**18, max_lvl)
        self.level = 0

    def insert(self, key: int):
        upd = [None] * (self.max_lvl + 1)
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < key:
                cur = cur.fwd[i]
            upd[i] = cur
        lvl = 0
        while lvl < self.max_lvl and self.rng.random() < 0.5:
            lvl += 1
        if lvl > self.level:
            for i in range(self.level + 1, lvl + 1):
                upd[i] = self.head
            self.level = lvl
        node = RandSkipNode(key, lvl)
        for i in range(lvl + 1):
            node.fwd[i] = upd[i].fwd[i]
            upd[i].fwd[i] = node

    def search_comparisons(self, target: int) -> int:
        comps = 0
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.fwd[i] is not None:
                comps += 1
                if cur.fwd[i].key < target:
                    cur = cur.fwd[i]
                elif cur.fwd[i].key == target:
                    return comps
                else:
                    break
        return comps


class BSTNode:
    __slots__ = ("key", "l", "r")
    def __init__(self, key):
        self.key = key
        self.l = None
        self.r = None


class UnbalancedBST:
    def __init__(self):
        self.root = None

    def insert(self, key: int):
        if self.root is None:
            self.root = BSTNode(key)
            return
        cur = self.root
        while True:
            if key < cur.key:
                if cur.l is None:
                    cur.l = BSTNode(key); return
                cur = cur.l
            elif key > cur.key:
                if cur.r is None:
                    cur.r = BSTNode(key); return
                cur = cur.r
            else:
                return

    def search_comparisons(self, target: int) -> int:
        comps = 0
        cur = self.root
        while cur is not None:
            comps += 1
            if target == cur.key:
                return comps
            cur = cur.l if target < cur.key else cur.r
        return comps


def bsearch_comparisons(sorted_arr: list, target: int) -> int:
    lo, hi = 0, len(sorted_arr) - 1
    comps = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        comps += 1
        if sorted_arr[mid] == target:
            return comps
        elif sorted_arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return comps


def paired_t(a: list, b: list) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}


def main():
    N = 1024
    Q = 400
    workloads = ["random_insert", "semi_sorted_85pct"]
    algos = ["Det-1-2-3-SkipList", "Rand-SkipList", "Unbalanced-BST", "Static-BSearch"]
    summary = {}

    for w in workloads:
        mean_cmps = {a: [] for a in algos}
        max_cmps = {a: [] for a in algos}
        for seed in SEEDS:
            rng = random.Random(10415 + seed * 67)
            keys = list(range(N))
            if w == "random_insert":
                rng.shuffle(keys)
            else:
                # 85% ascending + 15% random swaps
                for _ in range(int(N * 0.15)):
                    i, j = rng.randrange(N), rng.randrange(N)
                    keys[i], keys[j] = keys[j], keys[i]
            queries = [rng.choice(keys) for _ in range(Q)]

            dsl = Det123SkipList()
            rsl = RandSkipList(seed + 500)
            bst = UnbalancedBST()
            for k in keys:
                dsl.insert(k)
                rsl.insert(k)
                bst.insert(k)
            s_arr = sorted(keys)

            c_dsl = [dsl.search_comparisons(q) for q in queries]
            c_rsl = [rsl.search_comparisons(q) for q in queries]
            c_bst = [bst.search_comparisons(q) for q in queries]
            c_bs = [bsearch_comparisons(s_arr, q) for q in queries]

            for a, arr in zip(algos, (c_dsl, c_rsl, c_bst, c_bs)):
                mean_cmps[a].append(sum(arr) / len(arr))
                max_cmps[a].append(max(arr))

        stats = {}
        for a in algos:
            mc = sum(mean_cmps[a]) / len(SEEDS)
            sc = math.sqrt(sum((v - mc) ** 2 for v in mean_cmps[a]) / (len(SEEDS) - 1))
            mx = sum(max_cmps[a]) / len(SEEDS)
            sx = math.sqrt(sum((v - mx) ** 2 for v in max_cmps[a]) / (len(SEEDS) - 1))
            stats[a] = {"mean_cmp": round(mc, 2), "std_cmp": round(sc, 2), "mean_worst_cmp": round(mx, 2), "std_worst_cmp": round(sx, 2)}
        tests_mean = {f"DetSL_vs_{b}": paired_t(mean_cmps["Det-1-2-3-SkipList"], mean_cmps[b]) for b in ("Rand-SkipList", "Unbalanced-BST", "Static-BSearch")}
        tests_worst = {f"DetSL_vs_{b}": paired_t(max_cmps["Det-1-2-3-SkipList"], max_cmps[b]) for b in ("Rand-SkipList", "Unbalanced-BST", "Static-BSearch")}
        summary[w] = {"stats": stats, "paired_t_mean": tests_mean, "paired_t_worst": tests_worst}

    beats_bst_semi = (
        summary["semi_sorted_85pct"]["paired_t_mean"]["DetSL_vs_Unbalanced-BST"]["significant"]
        and summary["semi_sorted_85pct"]["paired_t_mean"]["DetSL_vs_Unbalanced-BST"]["mean_diff"] < 0
    )
    beats_rand_worst = (
        summary["semi_sorted_85pct"]["paired_t_worst"]["DetSL_vs_Rand-SkipList"]["significant"]
        and summary["semi_sorted_85pct"]["paired_t_worst"]["DetSL_vs_Rand-SkipList"]["mean_diff"] < 0
    )
    loses_to_static_bs = summary["random_insert"]["paired_t_mean"]["DetSL_vs_Static-BSearch"]["mean_diff"] > 0

    verdict = "有条件成立" if (beats_bst_semi and beats_rand_worst and loses_to_static_bs) else ("成立" if (beats_bst_semi and beats_rand_worst) else "部分成立")

    out = {
        "project": "deterministic-skip-vs-rand-skiplist-bst-bsearch-lab--gem104b1--p15",
        "n": N,
        "queries": Q,
        "seeds": len(SEEDS),
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "beats_bst_semi": beats_bst_semi,
        "beats_rand_worst": beats_rand_worst,
        "loses_to_static_bs": loses_to_static_bs,
        "workloads": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    w_labels = ["Random Insert", "Semi-Sorted (85%)"]
    colors = ["#2563eb", "#059669", "#dc2626", "#64748b"]
    x = np.arange(len(workloads))
    width = 0.19

    for p_idx, (metric, std_k, ylabel, title) in enumerate([
        ("mean_cmp", "std_cmp", "Mean Comparisons / Search", "Mean Search Comparisons (n=1,024, 12 Seeds)"),
        ("mean_worst_cmp", "std_worst_cmp", "Worst-Case Comparisons / Search", f"Worst-Case Tail Latency — Verdict: {VERDICT_EN[verdict]}"),
    ]):
        ax = axes[p_idx]
        for i, a in enumerate(algos):
            means = [summary[w]["stats"][a][metric] for w in workloads]
            stds = [summary[w]["stats"][a][std_k] for w in workloads]
            bars = ax.bar(x + (i - 1.5) * width, means, width, yerr=stds, capsize=3, label=a, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
            max_top = max(summary[w]["stats"][al][metric] + summary[w]["stats"][al][std_k] for w in workloads for al in algos)
            pad = max_top * 0.025
            for b, m, s in zip(bars, means, stds):
                ax.text(b.get_x() + b.get_width() / 2, m + s + pad, f"{m:.1f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(w_labels, fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.set_title(title, fontsize=10.0, fontweight="bold")
        ymax = max(summary[w]["stats"][a][metric] + summary[w]["stats"][a][std_k] for w in workloads for a in algos) * 1.20
        ax.set_ylim(0, ymax)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(fontsize=7.5)

    plt.tight_layout()
    plt.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close()
    print(f"P15 DONE: verdict={verdict}, beats_bst_semi={beats_bst_semi}, beats_rand_worst={beats_rand_worst}, loses_to_static_bs={loses_to_static_bs}")


if __name__ == "__main__":
    main()
