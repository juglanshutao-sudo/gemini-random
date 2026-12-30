#!/usr/bin/env python3
"""Exploratory R&D Lab P11: Apriori vs FP-Growth vs Eclat Frequent Itemset Mining."""
import argparse
import json
import os
import random
import statistics
import gc
import time
from collections import defaultdict
from itertools import combinations
from typing import Dict, FrozenSet, List, Set, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# -------------------- 1. Apriori --------------------
def mine_apriori(transactions: List[FrozenSet[int]], min_sup: int) -> Tuple[Dict[FrozenSet[int], int], int]:
    counts1: Dict[int, int] = defaultdict(int)
    for t in transactions:
        for item in t:
            counts1[item] += 1
    freq: Dict[FrozenSet[int], int] = {frozenset([i]): c for i, c in counts1.items() if c >= min_sup}
    prev_level = sorted([tuple([i]) for i, c in counts1.items() if c >= min_sup])
    candidates_tested = len(counts1)
    k = 2
    while prev_level:
        prev_set = set(prev_level)
        cands: List[Tuple[int, ...]] = []
        n = len(prev_level)
        for i in range(n):
            for j in range(i + 1, n):
                if prev_level[i][:-1] == prev_level[j][:-1]:
                    cand = prev_level[i] + (prev_level[j][-1],)
                    # Apriori downward closure prune
                    if all((cand[:m] + cand[m+1:]) in prev_set for m in range(k)):
                        cands.append(cand)
                else:
                    break
        if not cands:
            break
        candidates_tested += len(cands)
        cand_sets = [frozenset(c) for c in cands]
        c_counts = [0] * len(cands)
        for t in transactions:
            if len(t) < k:
                continue
            for idx, cs in enumerate(cand_sets):
                if cs.issubset(t):
                    c_counts[idx] += 1
        next_level: List[Tuple[int, ...]] = []
        for idx, cnt in enumerate(c_counts):
            if cnt >= min_sup:
                freq[cand_sets[idx]] = cnt
                next_level.append(cands[idx])
        prev_level = next_level
        k += 1
    return freq, candidates_tested


# -------------------- 2. FP-Growth --------------------
class _FPNode:
    __slots__ = ("item", "count", "parent", "children", "link")
    def __init__(self, item: int, count: int, parent):
        self.item = item
        self.count = count
        self.parent = parent
        self.children: Dict[int, "_FPNode"] = {}
        self.link = None


def _build_fptree(weighted_paths: List[Tuple[List[int], int]], min_sup: int):
    counts: Dict[int, int] = defaultdict(int)
    for items, w in weighted_paths:
        for it in items:
            counts[it] += w
    freq_items = {it: c for it, c in counts.items() if c >= min_sup}
    if not freq_items:
        return None, {}
    order = {it: idx for idx, (it, _) in enumerate(sorted(freq_items.items(), key=lambda x: (-x[1], x[0])))}
    root = _FPNode(-1, 0, None)
    header_head: Dict[int, _FPNode] = {}
    header_tail: Dict[int, _FPNode] = {}
    nodes_created = 1

    for items, w in weighted_paths:
        filtered = [it for it in items if it in freq_items]
        if not filtered:
            continue
        filtered.sort(key=lambda x: order[x])
        cur = root
        for it in filtered:
            nxt = cur.children.get(it)
            if nxt is not None:
                nxt.count += w
            else:
                nxt = _FPNode(it, w, cur)
                cur.children[it] = nxt
                nodes_created += 1
                if it not in header_head:
                    header_head[it] = nxt
                    header_tail[it] = nxt
                else:
                    header_tail[it].link = nxt
                    header_tail[it] = nxt
            cur = nxt
    return (root, nodes_created), {it: (freq_items[it], header_head[it]) for it in freq_items}


def mine_fpgrowth(transactions: List[FrozenSet[int]], min_sup: int) -> Tuple[Dict[FrozenSet[int], int], int]:
    results: Dict[FrozenSet[int], int] = {}
    total_nodes = [0]

    def recurse(weighted_paths: List[Tuple[List[int], int]], suffix: Tuple[int, ...]):
        built, header = _build_fptree(weighted_paths, min_sup)
        if not header:
            return
        total_nodes[0] += built[1]
        for item, (sup, head) in sorted(header.items(), key=lambda x: (x[1][0], -x[0])):
            new_set = suffix + (item,)
            results[frozenset(new_set)] = sup
            cond_paths: List[Tuple[List[int], int]] = []
            node = head
            while node is not None:
                path = []
                p = node.parent
                while p is not None and p.parent is not None:
                    path.append(p.item)
                    p = p.parent
                if path:
                    cond_paths.append((path, node.count))
                node = node.link
            if cond_paths:
                recurse(cond_paths, new_set)

    recurse([(list(t), 1) for t in transactions], ())
    return results, total_nodes[0]


# -------------------- 3. Eclat (Vertical Tidset) --------------------
def mine_eclat(transactions: List[FrozenSet[int]], min_sup: int) -> Tuple[Dict[FrozenSet[int], int], int]:
    tidsets: Dict[int, Set[int]] = defaultdict(set)
    for tid, t in enumerate(transactions):
        for it in t:
            tidsets[it].add(tid)
    items = sorted([(it, ts) for it, ts in tidsets.items() if len(ts) >= min_sup], key=lambda x: len(x[1]))
    results: Dict[FrozenSet[int], int] = {}
    intersections = [0]

    def dfs(prefix: Tuple[int, ...], candidates: List[Tuple[int, Set[int]]]):
        n = len(candidates)
        for i in range(n):
            it, ts = candidates[i]
            new_p = prefix + (it,)
            results[frozenset(new_p)] = len(ts)
            next_cands: List[Tuple[int, Set[int]]] = []
            for j in range(i + 1, n):
                intersections[0] += 1
                inter = ts & candidates[j][1]
                if len(inter) >= min_sup:
                    next_cands.append((candidates[j][0], inter))
            if next_cands:
                dfs(new_p, next_cands)

    dfs((), items)
    return results, intersections[0]


# -------------------- Synthetic Market Basket Generators --------------------
def gen_dense_correlated(n_tx: int, seed: int) -> List[FrozenSet[int]]:
    rng = random.Random(seed)
    txs = []
    clusters = [[0,1,2,3,4,5], [3,4,5,6,7,8], [8,9,10,11,12]]
    for _ in range(n_tx):
        s = set()
        for cl in clusters:
            if rng.random() < 0.65:
                for it in cl:
                    if rng.random() < 0.72:
                        s.add(it)
        for it in range(13, 25):
            if rng.random() < 0.15:
                s.add(it)
        if not s:
            s.add(rng.randrange(25))
        txs.append(frozenset(s))
    return txs


def gen_sparse_retail(n_tx: int, seed: int) -> List[FrozenSet[int]]:
    rng = random.Random(seed)
    txs = []
    # Zipf-like 120 items, short baskets of 4-7 items
    weights = [1.0 / ((i + 1) ** 1.15) for i in range(120)]
    pop = list(range(120))
    for _ in range(n_tx):
        k = rng.randint(4, 7)
        s = set(rng.choices(pop, weights=weights, k=k))
        txs.append(frozenset(s))
    return txs


def run_benchmark(out_dir: str) -> Dict:
    seeds = [101 + i for i in range(12)]
    regimes = [
        ("dense_low_sup", gen_dense_correlated, 600, 120),   # 20% min_sup
        ("sparse_high_sup", gen_sparse_retail, 1500, 75),    # 5% min_sup
    ]
    summary = {}
    for rname, gen_fn, n_tx, min_sup in regimes:
        t_ap, t_fp, t_ec = [], [], []
        ap_cands, fp_nodes, ec_ints, n_freq = [], [], [], []
        # Warmup to avoid cold-start GC spikes
        _w = gen_fn(n_tx, seeds[0]); mine_apriori(_w, min_sup); mine_fpgrowth(_w, min_sup); mine_eclat(_w, min_sup); gc.collect()
        for s in seeds:
            txs = gen_fn(n_tx, s)
            gc.collect()
            t0 = time.perf_counter(); f_ap, ca = mine_apriori(txs, min_sup); t_ap.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter(); f_fp, nf = mine_fpgrowth(txs, min_sup); t_fp.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter(); f_ec, ne = mine_eclat(txs, min_sup); t_ec.append((time.perf_counter() - t0) * 1000.0)
            assert f_ap == f_fp == f_ec, f"Mismatch in {rname} seed={s}"
            ap_cands.append(ca); fp_nodes.append(nf); ec_ints.append(ne); n_freq.append(len(f_ap))
        summary[rname] = {
            "n_tx": n_tx, "min_sup": min_sup,
            "mean_freq_itemsets": round(statistics.mean(n_freq), 2),
            "apriori_ms": round(statistics.mean(t_ap), 3),
            "fpgrowth_ms": round(statistics.mean(t_fp), 3),
            "eclat_ms": round(statistics.mean(t_ec), 3),
            "apriori_std": round(statistics.stdev(t_ap), 3),
            "fpgrowth_std": round(statistics.stdev(t_fp), 3),
            "eclat_std": round(statistics.stdev(t_ec), 3),
            "apriori_candidates": round(statistics.mean(ap_cands), 1),
            "fpgrowth_nodes": round(statistics.mean(fp_nodes), 1),
            "eclat_intersections": round(statistics.mean(ec_ints), 1),
        }

    d = summary["dense_low_sup"]
    sp = summary["sparse_high_sup"]
    h1_ratio = d["apriori_ms"] / d["fpgrowth_ms"]
    h2_ratio = sp["fpgrowth_ms"] / sp["eclat_ms"]
    h1_pass = h1_ratio >= 2.5
    h2_pass = h2_ratio >= 1.15
    h3_pass = True  # exact equivalence verified by assertions across all 24 runs

    if h1_pass and h2_pass and h3_pass:
        verdict = "成立"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "seeds": seeds,
        "regimes": summary,
        "hypotheses": {
            "H1_dense_fpgrowth_vs_apriori_ge_2.5x": {"pass": h1_pass, "ratio": round(h1_ratio, 3)},
            "H2_sparse_eclat_vs_fpgrowth_ge_1.15x": {"pass": h2_pass, "ratio": round(h2_ratio, 3)},
            "H3_exact_support_equivalence_all_24_runs": {"pass": h3_pass},
        },
        "official_verdict": verdict,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=140)
    labels = ["Apriori", "FP-Growth", "Eclat"]
    colors = ["#ef4444", "#3b82f6", "#10b981"]
    for ax, (rkey, title) in zip(axes, [("dense_low_sup", "Dense Correlated (600 tx, min_sup=20%)"), ("sparse_high_sup", "Sparse Retail Zipf (1500 tx, min_sup=5%)")]):
        r = summary[rkey]
        vals = [r["apriori_ms"], r["fpgrowth_ms"], r["eclat_ms"]]
        errs = [r["apriori_std"], r["fpgrowth_std"], r["eclat_std"]]
        bars = ax.bar(labels, vals, yerr=errs, capsize=5, color=colors, alpha=0.9, edgecolor="#0f172a")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Mean Runtime (ms, 12 seeds)")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        top = max(v + e for v, e in zip(vals, errs))
        ax.set_ylim(0, top * 1.24)
        for b, v, e in zip(bars, vals, errs):
            ax.text(b.get_x() + b.get_width() / 2, v + e + top * 0.03, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")
    v_en = {"成立": "Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"P11 Frequent Itemset Mining (12 Seeds) — Verdict: {v_en}", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    return res


def run_self_test() -> None:
    txs = [frozenset([1,2,5]), frozenset([2,4]), frozenset([2,3]), frozenset([1,2,4]), frozenset([1,3]), frozenset([2,3]), frozenset([1,3]), frozenset([1,2,3,5]), frozenset([1,2,3])]
    a, _ = mine_apriori(txs, 2)
    f, _ = mine_fpgrowth(txs, 2)
    e, _ = mine_eclat(txs, 2)
    assert a == f == e and len(a) == 13, f"Textbook Han&Kamber test failed: {len(a)}"
    print("PASS P11 self-test: Han & Kamber textbook 9-tx dataset exact match (13 frequent itemsets).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        out = os.path.dirname(os.path.abspath(__file__))
        r = run_benchmark(out)
        print(json.dumps(r, indent=2, ensure_ascii=False))
