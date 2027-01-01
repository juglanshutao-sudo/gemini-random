#!/usr/bin/env python3
"""Exploratory R&D Lab: Randomized Skip List vs AVL Tree, Treap & Sorted Array (bisect)."""
from __future__ import annotations
import gc
import statistics
import bisect, json, math, random, time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8161, 8173))  # 12 seeds
T_CRIT_DF11 = 2.201

def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False}

def mean_std(vals: List[float]) -> Tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / max(1, len(vals) - 1)
    return m, math.sqrt(v)

# --- 1. Skip List ---
class SLNode:
    __slots__ = ("key", "fwd")
    def __init__(self, key: int, level: int):
        self.key = key
        self.fwd: List[Optional[SLNode]] = [None] * (level + 1)

class SkipList:
    def __init__(self, seed: int, max_lvl: int = 16):
        self.max_lvl = max_lvl
        self.level = 0
        self.head = SLNode(-10**18, max_lvl)
        self.rng = random.Random(seed)

    def _rand_level(self) -> int:
        lvl = 0
        while self.rng.random() < 0.5 and lvl < self.max_lvl:
            lvl += 1
        return lvl

    def insert(self, key: int) -> None:
        update = [self.head] * (self.max_lvl + 1)
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < key:
                cur = cur.fwd[i]
            update[i] = cur
        nxt = cur.fwd[0]
        if nxt is not None and nxt.key == key:
            return
        lvl = self._rand_level()
        if lvl > self.level:
            self.level = lvl
        node = SLNode(key, lvl)
        for i in range(lvl + 1):
            node.fwd[i] = update[i].fwd[i]
            update[i].fwd[i] = node

    def contains(self, key: int) -> bool:
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < key:
                cur = cur.fwd[i]
        cur = cur.fwd[0]
        return cur is not None and cur.key == key

    def range_query(self, lo: int, hi: int) -> List[int]:
        cur = self.head
        for i in range(self.level, -1, -1):
            while cur.fwd[i] is not None and cur.fwd[i].key < lo:
                cur = cur.fwd[i]
        cur = cur.fwd[0]
        out = []
        while cur is not None and cur.key <= hi:
            out.append(cur.key)
            cur = cur.fwd[0]
        return out

# --- 2. AVL Tree ---
class AVLNode:
    __slots__ = ("key", "left", "right", "h")
    def __init__(self, key: int):
        self.key = key
        self.left: Optional[AVLNode] = None
        self.right: Optional[AVLNode] = None
        self.h = 1

class AVLTree:
    def __init__(self):
        self.root: Optional[AVLNode] = None

    @staticmethod
    def _h(n: Optional[AVLNode]) -> int:
        return n.h if n is not None else 0

    @classmethod
    def _rot_r(cls, y: AVLNode) -> AVLNode:
        x = y.left; t2 = x.right
        x.right = y; y.left = t2
        y.h = 1 + max(cls._h(y.left), cls._h(y.right))
        x.h = 1 + max(cls._h(x.left), cls._h(x.right))
        return x

    @classmethod
    def _rot_l(cls, x: AVLNode) -> AVLNode:
        y = x.right; t2 = y.left
        y.left = x; x.right = t2
        x.h = 1 + max(cls._h(x.left), cls._h(x.right))
        y.h = 1 + max(cls._h(y.left), cls._h(y.right))
        return y

    def _ins(self, n: Optional[AVLNode], key: int) -> AVLNode:
        if n is None:
            return AVLNode(key)
        if key < n.key:
            n.left = self._ins(n.left, key)
        elif key > n.key:
            n.right = self._ins(n.right, key)
        else:
            return n
        lh, rh = self._h(n.left), self._h(n.right)
        n.h = 1 + (lh if lh > rh else rh)
        bal = lh - rh
        if bal > 1:
            if key > n.left.key:
                n.left = self._rot_l(n.left)
            return self._rot_r(n)
        if bal < -1:
            if key < n.right.key:
                n.right = self._rot_r(n.right)
            return self._rot_l(n)
        return n

    def insert(self, key: int) -> None:
        self.root = self._ins(self.root, key)

    def contains(self, key: int) -> bool:
        cur = self.root
        while cur is not None:
            if key == cur.key: return True
            cur = cur.left if key < cur.key else cur.right
        return False

    def range_query(self, lo: int, hi: int) -> List[int]:
        out: List[int] = []
        def dfs(n: Optional[AVLNode]):
            if n is None: return
            if n.key > lo: dfs(n.left)
            if lo <= n.key <= hi: out.append(n.key)
            if n.key < hi: dfs(n.right)
        dfs(self.root)
        return out

# --- 3. Treap ---
class TreapNode:
    __slots__ = ("key", "prio", "left", "right")
    def __init__(self, key: int, prio: float):
        self.key = key
        self.prio = prio
        self.left: Optional[TreapNode] = None
        self.right: Optional[TreapNode] = None

class Treap:
    def __init__(self, seed: int):
        self.root: Optional[TreapNode] = None
        self.rng = random.Random(seed)

    def _ins(self, n: Optional[TreapNode], key: int) -> TreapNode:
        if n is None:
            return TreapNode(key, self.rng.random())
        if key < n.key:
            n.left = self._ins(n.left, key)
            if n.left.prio > n.prio:
                x = n.left; n.left = x.right; x.right = n
                return x
        elif key > n.key:
            n.right = self._ins(n.right, key)
            if n.right.prio > n.prio:
                x = n.right; n.right = x.left; x.left = n
                return x
        return n

    def insert(self, key: int) -> None:
        self.root = self._ins(self.root, key)

    def contains(self, key: int) -> bool:
        cur = self.root
        while cur is not None:
            if key == cur.key: return True
            cur = cur.left if key < cur.key else cur.right
        return False

    def range_query(self, lo: int, hi: int) -> List[int]:
        out: List[int] = []
        def dfs(n: Optional[TreapNode]):
            if n is None: return
            if n.key > lo: dfs(n.left)
            if lo <= n.key <= hi: out.append(n.key)
            if n.key < hi: dfs(n.right)
        dfs(self.root)
        return out

# --- 4. Sorted Array (bisect) ---
class SortedArray:
    def __init__(self):
        self.arr: List[int] = []

    def insert(self, key: int) -> None:
        i = bisect.bisect_left(self.arr, key)
        if i == len(self.arr) or self.arr[i] != key:
            self.arr.insert(i, key)

    def contains(self, key: int) -> bool:
        i = bisect.bisect_left(self.arr, key)
        return i < len(self.arr) and self.arr[i] == key

    def range_query(self, lo: int, hi: int) -> List[int]:
        i = bisect.bisect_left(self.arr, lo)
        j = bisect.bisect_right(self.arr, hi)
        return self.arr[i:j]

def verify_equivalence() -> None:
    rng = random.Random(99)
    keys = rng.sample(range(2000), 300)
    ds = [SkipList(1), AVLTree(), Treap(2), SortedArray()]
    for k in keys:
        for d in ds:
            d.insert(k)
    for q in range(0, 2000, 17):
        hits = [d.contains(q) for d in ds]
        assert len(set(hits)) == 1, f"contains mismatch at {q}"
    for lo in range(0, 1800, 90):
        rqs = [d.range_query(lo, lo + 120) for d in ds]
        assert all(r == rqs[0] for r in rqs), f"range mismatch at {lo}"

def _bench_median_ms(fn, reps: int = 5) -> float:
    fn()  # warmup
    samples: List[float] = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(reps):
            t0 = time.perf_counter()
            fn()
            samples.append((time.perf_counter() - t0) * 1000.0)
    finally:
        gc.enable()
    return float(statistics.median(samples))

def run_regime(regime: str, seed: int) -> Dict[str, float]:
    rng = random.Random(seed)
    res: Dict[str, float] = {}
    if regime == "A_random_insert_lookup":
        ins = rng.sample(range(50000), 2200)
        qrys = [rng.randint(0, 50000) for _ in range(1500)]
        for name, factory in [
            ("skiplist", lambda: SkipList(seed + 1)),
            ("avl", AVLTree),
            ("treap", lambda: Treap(seed + 2)),
            ("sorted_array", SortedArray),
        ]:
            def _work(f=factory):
                ds = f()
                for k in ins: ds.insert(k)
                hits = sum(1 for q in qrys if ds.contains(q))
                assert hits >= 0
            res[name] = _bench_median_ms(_work, reps=5)
    elif regime == "B_monotonic_sorted_insert":
        ins = list(range(2200))
        qrys = [rng.randint(0, 2500) for _ in range(1500)]
        for name, factory in [
            ("skiplist", lambda: SkipList(seed + 3)),
            ("avl", AVLTree),
            ("treap", lambda: Treap(seed + 4)),
            ("sorted_array", SortedArray),
        ]:
            def _work(f=factory):
                ds = f()
                for k in ins: ds.insert(k)
                hits = sum(1 for q in qrys if ds.contains(q))
                assert hits >= 0
            res[name] = _bench_median_ms(_work, reps=5)
    else:  # C_range_scan_heavy
        ins = rng.sample(range(10000), 1800)
        ranges = [(lo, lo + 250) for lo in [rng.randint(0, 9500) for _ in range(450)]]
        for name, factory in [
            ("skiplist", lambda: SkipList(seed + 5)),
            ("avl", AVLTree),
            ("treap", lambda: Treap(seed + 6)),
            ("sorted_array", SortedArray),
        ]:
            ds = factory()
            for k in ins: ds.insert(k)
            def _work(d=ds):
                total_items = sum(len(d.range_query(lo, hi)) for lo, hi in ranges)
                assert total_items > 0
            res[name] = _bench_median_ms(_work, reps=5)
    return res

def main() -> None:
    verify_equivalence()
    regimes = ["A_random_insert_lookup", "B_monotonic_sorted_insert", "C_range_scan_heavy"]
    methods = ["skiplist", "avl", "treap", "sorted_array"]
    raw = {r: {m: [] for m in methods} for r in regimes}
    for r in regimes:
        for s in SEEDS:
            out = run_regime(r, s)
            for m in methods:
                raw[r][m].append(out[m])

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {}
        ttests[r] = {}
        for m in methods:
            mu, sd = mean_std(raw[r][m])
            summary[r][m] = {"mean_ms": round(mu, 3), "std_ms": round(sd, 3)}
        for b in ["avl", "treap", "sorted_array"]:
            ttests[r][f"skiplist_vs_{b}"] = paired_t_df11(raw[r]["skiplist"], raw[r][b])

    sl_beats_avl_a = ttests["A_random_insert_lookup"]["skiplist_vs_avl"]["significant"] and ttests["A_random_insert_lookup"]["skiplist_vs_avl"]["mean_diff"] < 0
    sl_beats_avl_c = ttests["C_range_scan_heavy"]["skiplist_vs_avl"]["significant"] and ttests["C_range_scan_heavy"]["skiplist_vs_avl"]["mean_diff"] < 0
    sa_beats_sl_c = ttests["C_range_scan_heavy"]["skiplist_vs_sorted_array"]["significant"] and ttests["C_range_scan_heavy"]["skiplist_vs_sorted_array"]["mean_diff"] > 0
    if sl_beats_avl_c and sa_beats_sl_c:
        verdict = "有条件成立"
    elif sl_beats_avl_a and sl_beats_avl_c:
        verdict = "成立"
    else:
        verdict = "部分成立"

    results = {
        "project": "skiplist-vs-avl-treap-sortedlist-dict-lab--gem81d6--p15",
        "seeds": SEEDS,
        "summary_ms": summary,
        "paired_t_tests_df11": ttests,
        "verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6), dpi=150)
    titles = [
        "Regime A: Random Insert+Lookup (N=2200)",
        "Regime B: Monotonic Insert+Lookup (N=2200)",
        "Regime C: Range-Scan Heavy (450 queries)",
    ]
    labels = ["Skip List", "AVL Tree", "Treap", "Sorted Array"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    for ax, r, title in zip(axes, regimes, titles):
        means = [summary[r][m]["mean_ms"] for m in methods]
        stds = [summary[r][m]["std_ms"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        top = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top * 1.24)
        for bar, mu, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, mu + sd + top * 0.03,
                    f"{mu:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel("Wall-Clock Time (ms, lower is better)", fontsize=8.5)
        ax.tick_params(axis="x", labelsize=8.5, rotation=12)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}
    fig.suptitle(f"Ordered Dictionary Benchmarks (12 Seeds, Paired t df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P15_DONE verdict={VERDICT_EN[verdict]} A={summary['A_random_insert_lookup']} C={summary['C_range_scan_heavy']}")

if __name__ == "__main__":
    main()
