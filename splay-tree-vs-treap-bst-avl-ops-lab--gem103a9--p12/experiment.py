#!/usr/bin/env python3
"""Exploratory R&D: Splay Tree vs Randomized Treap vs AVL Tree vs Unbalanced BST under Zipfian vs Uniform Lookups."""
import json, math, random
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(10301, 10313))
T_CRIT_11 = 2.201
N_KEYS = 800
N_QUERIES = 4000

def paired_t_stat(a, b):
    diffs = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_d = float(np.mean(diffs))
    sd = float(np.std(diffs, ddof=1))
    t_val = mean_d / (sd / math.sqrt(len(diffs))) if sd > 1e-15 else 0.0
    return mean_d, sd, float(t_val)

class BSTNode:
    __slots__ = ("k", "l", "r")
    def __init__(self, k): self.k = k; self.l = None; self.r = None

class UnbalancedBST:
    def __init__(self): self.root = None
    def insert(self, k):
        if not self.root: self.root = BSTNode(k); return
        cur = self.root
        while True:
            if k < cur.k:
                if cur.l: cur = cur.l
                else: cur.l = BSTNode(k); return
            else:
                if cur.r: cur = cur.r
                else: cur.r = BSTNode(k); return
    def search(self, k):
        cur = self.root; cmp = 0
        while cur:
            cmp += 1
            if k == cur.k: return cmp
            cur = cur.l if k < cur.k else cur.r
        return cmp

class AVLNode:
    __slots__ = ("k", "l", "r", "h")
    def __init__(self, k): self.k = k; self.l = None; self.r = None; self.h = 1

class AVLTree:
    def __init__(self): self.root = None
    def _h(self, n): return n.h if n else 0
    def _upd(self, n): n.h = 1 + max(self._h(n.l), self._h(n.r))
    def _rot_r(self, y):
        x = y.l; y.l = x.r; x.r = y
        self._upd(y); self._upd(x); return x
    def _rot_l(self, x):
        y = x.r; x.r = y.l; y.l = x
        self._upd(x); self._upd(y); return y
    def _ins(self, n, k):
        if not n: return AVLNode(k)
        if k < n.k: n.l = self._ins(n.l, k)
        else: n.r = self._ins(n.r, k)
        self._upd(n)
        bal = self._h(n.l) - self._h(n.r)
        if bal > 1:
            if k > n.l.k: n.l = self._rot_l(n.l)
            return self._rot_r(n)
        if bal < -1:
            if k < n.r.k: n.r = self._rot_r(n.r)
            return self._rot_l(n)
        return n
    def insert(self, k): self.root = self._ins(self.root, k)
    def search(self, k):
        cur = self.root; cmp = 0
        while cur:
            cmp += 1
            if k == cur.k: return cmp
            cur = cur.l if k < cur.k else cur.r
        return cmp

class TreapNode:
    __slots__ = ("k", "p", "l", "r")
    def __init__(self, k, p): self.k = k; self.p = p; self.l = None; self.r = None

class Treap:
    def __init__(self, rng): self.root = None; self.rng = rng
    def _rot_r(self, y):
        x = y.l; y.l = x.r; x.r = y; return x
    def _rot_l(self, x):
        y = x.r; x.r = y.l; y.l = x; return y
    def _ins(self, n, k):
        if not n: return TreapNode(k, self.rng.random())
        if k < n.k:
            n.l = self._ins(n.l, k)
            if n.l.p > n.p: n = self._rot_r(n)
        else:
            n.r = self._ins(n.r, k)
            if n.r.p > n.p: n = self._rot_l(n)
        return n
    def insert(self, k): self.root = self._ins(self.root, k)
    def search(self, k):
        cur = self.root; cmp = 0
        while cur:
            cmp += 1
            if k == cur.k: return cmp
            cur = cur.l if k < cur.k else cur.r
        return cmp

class SplayNode:
    __slots__ = ("k", "l", "r", "p")
    def __init__(self, k): self.k = k; self.l = None; self.r = None; self.p = None

class SplayTree:
    def __init__(self): self.root = None
    def _rot_l(self, x):
        y = x.r; x.r = y.l
        if y.l: y.l.p = x
        y.p = x.p
        if not x.p: self.root = y
        elif x is x.p.l: x.p.l = y
        else: x.p.r = y
        y.l = x; x.p = y
    def _rot_r(self, x):
        y = x.l; x.l = y.r
        if y.r: y.r.p = x
        y.p = x.p
        if not x.p: self.root = y
        elif x is x.p.r: x.p.r = y
        else: x.p.l = y
        y.r = x; x.p = y
    def _splay(self, x):
        while x.p:
            p = x.p; g = p.p
            if not g:
                if x is p.l: self._rot_r(p)
                else: self._rot_l(p)
            elif x is p.l and p is g.l:
                self._rot_r(g); self._rot_r(p)
            elif x is p.r and p is g.r:
                self._rot_l(g); self._rot_l(p)
            elif x is p.r and p is g.l:
                self._rot_l(p); self._rot_r(g)
            else:
                self._rot_r(p); self._rot_l(g)
    def insert(self, k):
        z = self.root; p = None
        while z:
            p = z
            z = z.l if k < z.k else z.r
        n = SplayNode(k); n.p = p
        if not p: self.root = n
        elif k < p.k: p.l = n
        else: p.r = n
        self._splay(n)
    def search(self, k):
        cur = self.root; cmp = 0; last = None
        while cur:
            last = cur; cmp += 1
            if k == cur.k:
                self._splay(cur); return cmp
            cur = cur.l if k < cur.k else cur.r
        if last: self._splay(last)
        return cmp

def run_workload(mode):
    trees = ["Splay", "AVL", "Treap", "BST"]
    res = {t: [] for t in trees}
    ranks = np.arange(1, N_KEYS + 1, dtype=float)
    zipf_p = (1.0 / (ranks ** 1.35))
    zipf_p /= zipf_p.sum()

    for seed in SEEDS:
        rng = random.Random(seed)
        np_rng = np.random.default_rng(seed)
        keys = list(range(N_KEYS))
        rng.shuffle(keys)

        objs = {
            "Splay": SplayTree(),
            "AVL": AVLTree(),
            "Treap": Treap(random.Random(seed + 999)),
            "BST": UnbalancedBST(),
        }
        for k in keys:
            for o in objs.values():
                o.insert(k)

        if mode == "zipf":
            hot_order = keys[:]
            rng.shuffle(hot_order)
            idxs = np_rng.choice(N_KEYS, size=N_QUERIES, p=zipf_p)
            queries = [hot_order[i] for i in idxs]
        else:
            queries = [rng.randrange(N_KEYS) for _ in range(N_QUERIES)]

        for name, o in objs.items():
            total_cmp = sum(o.search(q) for q in queries)
            res[name].append(total_cmp / N_QUERIES)

    summary = {t: {"mean_cmp": float(np.mean(v)), "std": float(np.std(v, ddof=1)), "per_seed": v}
               for t, v in res.items()}
    comps = {}
    for other in ("AVL", "Treap", "BST"):
        md, sd, tv = paired_t_stat(res["Splay"], res[other])
        comps[f"Splay_vs_{other}"] = {
            "mean_diff": md, "std_diff": sd, "t_stat": tv, "df": len(SEEDS) - 1,
            "t_crit": T_CRIT_11, "significant": abs(tv) > T_CRIT_11
        }
    return summary, comps

def main():
    sz, cz = run_workload("zipf")
    su, cu = run_workload("uniform")

    wins_zipf = all(cz[f"Splay_vs_{b}"]["mean_diff"] < 0 and cz[f"Splay_vs_{b}"]["significant"] for b in ("AVL", "Treap", "BST"))
    loses_unif_avl = cu["Splay_vs_AVL"]["mean_diff"] > 0 and cu["Splay_vs_AVL"]["significant"]

    if wins_zipf and loses_unif_avl:
        verdict = "有条件成立"
    elif wins_zipf and not loses_unif_avl:
        verdict = "成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Splay Tree vs AVL vs Treap vs Unbalanced BST Lookup Depth",
        "seeds": SEEDS, "n_keys": N_KEYS, "n_queries": N_QUERIES,
        "hypothesis": "Splay Tree achieves significantly fewer mean node comparisons per lookup than AVL, Treap, and BST under Zipf(alpha=1.35) workloads, but trades off higher depth than AVL under uniform random lookups.",
        "failure_criterion": "Falsified if Splay Tree does not significantly beat AVL, Treap, and BST on Zipf(1.35) (|t| > 2.201, df=11); '有条件成立' if Splay wins on Zipf(1.35) but loses to AVL on Uniform.",
        "verdict": verdict,
        "zipf_1_35": {"summary": sz, "comparisons": cz},
        "uniform": {"summary": su, "comparisons": cu},
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.5), dpi=150)
    names = ["Splay", "AVL", "Treap", "BST"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    for ax, title, summ in [(axes[0], "Zipfian Skew (α = 1.35)", sz), (axes[1], "Uniform Random Lookups", su)]:
        means = [summ[n]["mean_cmp"] for n in names]
        stds = [summ[n]["std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=4, color=colors, alpha=0.88, width=0.55)
        ax.set_xticks(x); ax.set_xticklabels(names, fontsize=10)
        ax.set_ylabel("Mean Comparisons / Lookup", fontsize=9)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
        ymax = max(m + sd for m, sd in zip(means, stds))
        ax.set_ylim(0, ymax * 1.18)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width()/2, m + sd + ymax*0.025, f"{m:.2f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"BST Family Lookup Cost (N={N_KEYS}, Q={N_QUERIES}, 12 seeds)  |  Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P12 DONE | verdict={verdict} | Zipf Splay={sz['Splay']['mean_cmp']:.2f} AVL={sz['AVL']['mean_cmp']:.2f} t={cz['Splay_vs_AVL']['t_stat']:+.2f} | Unif Splay={su['Splay']['mean_cmp']:.2f} AVL={su['AVL']['mean_cmp']:.2f} t={cu['Splay_vs_AVL']['t_stat']:+.2f}")

if __name__ == "__main__":
    main()
