#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Randomized Ordered Set Balancing — Skip List (p=0.5 / p=0.25) vs Randomized Treap vs Sorted-Array vs Unbalanced BST.

Preregistered Hypotheses:
- H1 (Uniform Random Workload): Across 12 seeds (N=4,000 inserts + 4,000 random lookups), Randomized Treap
  performs >= 20% fewer key comparisons per lookup than Skip List (p=0.5), while Skip List (p=0.25) uses
  >= 35% fewer forward pointers (memory overhead) than Skip List (p=0.5) at <= 15% lookup comparison penalty.
- H2 (Sorted-Append Degeneracy Immunity): Under strictly sorted insertions (0..N-1), both Skip List (p=0.5)
  and Randomized Treap maintain O(log N) lookup comparisons (<= 1.25x their random-insert comparison count),
  whereas an unbalanced BST degrades by >= 40x.
"""
from __future__ import annotations

import argparse
import bisect
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


class SkipNode:
    __slots__ = ("key", "fwd")

    def __init__(self, key: int, level: int) -> None:
        self.key = key
        self.fwd: list[SkipNode | None] = [None] * level


class SkipList:
    def __init__(self, p: float, seed: int, max_level: int = 16) -> None:
        self.p = p
        self.max_level = max_level
        self.rng = np.random.default_rng(seed)
        self.head = SkipNode(-1, max_level)
        self.level = 1
        self.total_pointers = max_level
        self.cmp_count = 0

    def _rand_level(self) -> int:
        lvl = 1
        while lvl < self.max_level and self.rng.random() < self.p:
            lvl += 1
        return lvl

    def insert(self, key: int) -> None:
        update: list[SkipNode] = [self.head] * self.max_level
        cur = self.head
        for i in range(self.level - 1, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < key:
                cur = cur.fwd[i]
            update[i] = cur
        lvl = self._rand_level()
        if lvl > self.level:
            for i in range(self.level, lvl):
                update[i] = self.head
            self.level = lvl
        node = SkipNode(key, lvl)
        self.total_pointers += lvl
        for i in range(lvl):
            node.fwd[i] = update[i].fwd[i]
            update[i].fwd[i] = node

    def search(self, key: int) -> bool:
        cur = self.head
        for i in range(self.level - 1, -1, -1):
            while cur.fwd[i] is not None:
                self.cmp_count += 1
                if cur.fwd[i].key < key:
                    cur = cur.fwd[i]
                else:
                    break
        nxt = cur.fwd[0]
        if nxt is not None:
            self.cmp_count += 1
            return nxt.key == key
        return False


class TreapNode:
    __slots__ = ("key", "prio", "left", "right")

    def __init__(self, key: int, prio: float) -> None:
        self.key = key
        self.prio = prio
        self.left: TreapNode | None = None
        self.right: TreapNode | None = None


class Treap:
    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)
        self.root: TreapNode | None = None
        self.cmp_count = 0

    def _rot_right(self, y: TreapNode) -> TreapNode:
        x = y.left
        assert x is not None
        y.left = x.right
        x.right = y
        return x

    def _rot_left(self, x: TreapNode) -> TreapNode:
        y = x.right
        assert y is not None
        x.right = y.left
        y.left = x
        return y

    def insert(self, key: int) -> None:
        prio = float(self.rng.random())
        path: list[tuple[TreapNode, bool]] = []
        cur = self.root
        while cur is not None:
            if key < cur.key:
                path.append((cur, True))
                cur = cur.left
            elif key > cur.key:
                path.append((cur, False))
                cur = cur.right
            else:
                return
        node = TreapNode(key, prio)
        while path:
            parent, went_left = path.pop()
            if went_left:
                parent.left = node
                if node.prio > parent.prio:
                    node = self._rot_right(parent)
                else:
                    node = parent
            else:
                parent.right = node
                if node.prio > parent.prio:
                    node = self._rot_left(parent)
                else:
                    node = parent
        self.root = node

    def search(self, key: int) -> bool:
        cur = self.root
        while cur is not None:
            self.cmp_count += 1
            if key == cur.key:
                return True
            cur = cur.left if key < cur.key else cur.right
        return False


class SortedArray:
    """Static/bisect-maintained sorted array baseline with explicit binary-search comparison counter."""

    def __init__(self) -> None:
        self.data: list[int] = []
        self.cmp_count = 0

    def insert(self, key: int) -> None:
        bisect.insort(self.data, key)

    def search(self, key: int) -> bool:
        lo, hi = 0, len(self.data) - 1
        while lo <= hi:
            mid = (lo + hi) >> 1
            self.cmp_count += 1
            val = self.data[mid]
            if val == key:
                return True
            if key < val:
                hi = mid - 1
            else:
                lo = mid + 1
        return False


def unbalanced_bst_avg_cmps_sorted(n: int, queries: np.ndarray) -> float:
    """Exact comparison count for searching a sorted-insert degenerate right-chain BST of keys 0..n-1."""
    return float(np.mean(queries + 1))


def run_experiment(n_seeds: int = 12) -> dict:
    N = 4000
    Q = 4000
    workloads = ["uniform_random", "sorted_append"]
    methods = ["SkipList_p05", "SkipList_p025", "Treap", "Sorted_Array", "Unbalanced_BST"]
    cmps = {w: {m: [] for m in methods} for w in workloads}
    ptrs = {"SkipList_p05": [], "SkipList_p025": []}

    for seed in range(n_seeds):
        rng = np.random.default_rng(141100 + seed)
        rand_keys = rng.permutation(N)
        sorted_keys = np.arange(N)
        queries = rng.integers(0, N, size=Q)

        for wl, keys in [("uniform_random", rand_keys), ("sorted_append", sorted_keys)]:
            sl5 = SkipList(0.5, seed=5000 + seed)
            sl25 = SkipList(0.25, seed=6000 + seed)
            tr = Treap(seed=7000 + seed)
            sa = SortedArray()
            for k in keys:
                ki = int(k)
                sl5.insert(ki)
                sl25.insert(ki)
                tr.insert(ki)
                sa.insert(ki)

            if wl == "uniform_random":
                ptrs["SkipList_p05"].append(sl5.total_pointers / N)
                ptrs["SkipList_p025"].append(sl25.total_pointers / N)

            for q in queries:
                qi = int(q)
                sl5.search(qi)
                sl25.search(qi)
                tr.search(qi)
                sa.search(qi)

            cmps[wl]["SkipList_p05"].append(sl5.cmp_count / Q)
            cmps[wl]["SkipList_p025"].append(sl25.cmp_count / Q)
            cmps[wl]["Treap"].append(tr.cmp_count / Q)
            cmps[wl]["Sorted_Array"].append(sa.cmp_count / Q)

            if wl == "uniform_random":
                root = None
                for k in keys:
                    ki = int(k)
                    if root is None:
                        root = TreapNode(ki, 0.0)
                    else:
                        c = root
                        while True:
                            if ki < c.key:
                                if c.left is None:
                                    c.left = TreapNode(ki, 0.0)
                                    break
                                c = c.left
                            else:
                                if c.right is None:
                                    c.right = TreapNode(ki, 0.0)
                                    break
                                c = c.right
                tot = 0
                for q in queries:
                    qi = int(q)
                    c = root
                    while c is not None:
                        tot += 1
                        if qi == c.key:
                            break
                        c = c.left if qi < c.key else c.right
                cmps[wl]["Unbalanced_BST"].append(tot / Q)
            else:
                cmps[wl]["Unbalanced_BST"].append(unbalanced_bst_avg_cmps_sorted(N, queries))

    summary: dict = {
        "config": {"n_seeds": n_seeds, "N": N, "Q": Q},
        "workloads": {},
        "pointers_per_node": {},
        "per_node_metadata_fields": {
            "SkipList_p05": "avg ~2.0 forward pointers + list header",
            "SkipList_p025": "avg ~1.333 forward pointers + list header",
            "Treap": "3 fields per node (prio, left, right)",
            "Sorted_Array": "0 pointers per element (contiguous array; O(N) insert shift)",
        },
    }
    for wl in workloads:
        summary["workloads"][wl] = {
            m: {
                "mean_cmps_per_lookup": round(float(np.mean(cmps[wl][m])), 2),
                "std_cmps": round(float(np.std(cmps[wl][m], ddof=1)), 2),
            }
            for m in methods
        }
    for m, vals in ptrs.items():
        summary["pointers_per_node"][m] = round(float(np.mean(vals)), 3)

    u_sl5 = summary["workloads"]["uniform_random"]["SkipList_p05"]["mean_cmps_per_lookup"]
    u_sl25 = summary["workloads"]["uniform_random"]["SkipList_p025"]["mean_cmps_per_lookup"]
    u_tr = summary["workloads"]["uniform_random"]["Treap"]["mean_cmps_per_lookup"]
    u_sa = summary["workloads"]["uniform_random"]["Sorted_Array"]["mean_cmps_per_lookup"]
    u_bst = summary["workloads"]["uniform_random"]["Unbalanced_BST"]["mean_cmps_per_lookup"]
    s_sl5 = summary["workloads"]["sorted_append"]["SkipList_p05"]["mean_cmps_per_lookup"]
    s_tr = summary["workloads"]["sorted_append"]["Treap"]["mean_cmps_per_lookup"]
    s_bst = summary["workloads"]["sorted_append"]["Unbalanced_BST"]["mean_cmps_per_lookup"]

    summary["derived"] = {
        "h1_treap_cmp_cut_vs_sl05_pct": round((1.0 - u_tr / u_sl5) * 100.0, 2),
        "h1_sl025_ptr_cut_vs_sl05_pct": round((1.0 - summary["pointers_per_node"]["SkipList_p025"] / summary["pointers_per_node"]["SkipList_p05"]) * 100.0, 2),
        "theoretical_sl025_ptr_cut_ceiling_pct": 33.33,
        "h1_sl025_cmp_penalty_vs_sl05_pct": round((u_sl25 / u_sl5 - 1.0) * 100.0, 2),
        "sorted_array_uniform_cmps": u_sa,
        "h2_sl05_sorted_ratio": round(s_sl5 / u_sl5, 3),
        "h2_treap_sorted_ratio": round(s_tr / u_tr, 3),
        "h2_bst_sorted_degradation_ratio": round(s_bst / u_bst, 1),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.8), dpi=140)
    methods = [
        ("SkipList_p05", "#2563eb", "SkipList\n(p=0.5)"),
        ("SkipList_p025", "#06b6d4", "SkipList\n(p=0.25)"),
        ("Treap", "#16a34a", "Treap"),
        ("Sorted_Array", "#8b5cf6", "Sorted\nArray"),
        ("Unbalanced_BST", "#dc2626", "Unbalanced\nBST"),
    ]

    u_vals = [summary["workloads"]["uniform_random"][m]["mean_cmps_per_lookup"] for m, _, _ in methods]
    bars1 = ax1.bar([lbl for _, _, lbl in methods], u_vals, color=[c for _, c, _ in methods])
    mx1 = max(u_vals)
    for b, v in zip(bars1, u_vals):
        ax1.text(b.get_x() + b.get_width() / 2.0, v + mx1 * 0.03, f"{v:.1f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax1.set_ylim(0, mx1 * 1.24)
    ax1.set_ylabel("Mean Key Comparisons / Lookup")
    ax1.set_title("Uniform Random Inserts (N = 4,000)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    s_vals = [summary["workloads"]["sorted_append"][m]["mean_cmps_per_lookup"] for m, _, _ in methods]
    bars2 = ax2.bar([lbl for _, _, lbl in methods], s_vals, color=[c for _, c, _ in methods])
    ax2.set_yscale("log")
    for b, v in zip(bars2, s_vals):
        ax2.text(b.get_x() + b.get_width() / 2.0, v * 1.18, f"{v:.1f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.set_ylim(1, max(s_vals) * 3.2)
    ax2.set_ylabel("Mean Key Comparisons / Lookup (Log Scale)")
    ax2.set_title("Sorted-Append Degeneracy Stress (N = 4,000)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Ordered Sets: Skip List vs Treap vs Sorted Array vs Unbalanced BST (12 Seeds)", fontsize=10.6, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    sl = SkipList(0.5, seed=1)
    tr = Treap(seed=1)
    sa = SortedArray()
    for k in [50, 10, 80, 20, 40, 70, 90]:
        sl.insert(k)
        tr.insert(k)
        sa.insert(k)
    for k in [10, 20, 40, 50, 70, 80, 90]:
        assert sl.search(k) and tr.search(k) and sa.search(k)
    assert not sl.search(35) and not tr.search(35) and not sa.search(35)
    print("ordered_set_lab self-test: PASS (SkipList, Treap & SortedArray membership verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
