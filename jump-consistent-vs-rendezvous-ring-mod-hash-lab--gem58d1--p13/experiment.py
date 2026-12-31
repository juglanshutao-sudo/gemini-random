#!/usr/bin/env python3
"""Batch 58 P13: Jump Consistent Hash vs Rendezvous (HRW) vs Vnode Ring vs Modulo."""
from __future__ import annotations

import bisect
import json
import math
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1301, 1313))  # 12 seeds
N_KEYS = 20000
K_INIT = 16
VNODES = 150
T_CRIT_11 = 2.201


def paired_t_test(a: List[float], b: List[float]) -> Dict[str, float | bool]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 4),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant": abs(t_stat) > T_CRIT_11,
    }


def mix64(x: int) -> int:
    x &= 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return (x ^ (x >> 31)) & 0xFFFFFFFFFFFFFFFF


def jump_consistent_hash(key: int, num_buckets: int) -> int:
    b = -1
    j = 0
    k = key & 0xFFFFFFFFFFFFFFFF
    while j < num_buckets:
        b = j
        k = (k * 2862933555777941757 + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (float(1 << 31) / float((k >> 33) + 1)))
    return b


def rendezvous_hash(key: int, nodes: List[int]) -> int:
    best_node = nodes[0]
    best_score = -1
    for nd in nodes:
        sc = mix64(key ^ ((nd + 1) * 0x9E3779B97F4A7C15))
        if sc > best_score:
            best_score = sc
            best_node = nd
    return best_node


def build_ring(nodes: List[int], vnodes: int = VNODES) -> Tuple[List[int], List[int]]:
    pts = []
    for nd in nodes:
        for v in range(vnodes):
            h = mix64(((nd + 1) << 32) | (v + 1))
            pts.append((h, nd))
    pts.sort(key=lambda t: t[0])
    return [p[0] for p in pts], [p[1] for p in pts]


def ring_lookup(key: int, ring_hashes: List[int], ring_nodes: List[int]) -> int:
    idx = bisect.bisect_left(ring_hashes, key)
    if idx == len(ring_hashes):
        idx = 0
    return ring_nodes[idx]


def load_cv(assigns: List[int], nodes: List[int]) -> float:
    counts = {nd: 0 for nd in nodes}
    for a in assigns:
        counts[a] += 1
    vals = list(counts.values())
    mean = sum(vals) / len(vals)
    std = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))
    return 100.0 * std / mean


def run() -> None:
    out_dir = Path(__file__).resolve().parent
    algos = ["JumpHash", "Rendezvous", "VnodeRing", "Modulo"]
    metrics: Dict[str, Dict[str, List[float]]] = {
        a: {"cv_pct": [], "add_move_pct": [], "mid_rem_move_pct": [], "ms_20k": []} for a in algos
    }

    nodes_16 = list(range(K_INIT))
    nodes_17 = list(range(K_INIT + 1))
    # Arbitrary middle node removal: remove node 5 -> remaining IDs [0..4, 6..15]
    nodes_rem = [n for n in nodes_16 if n != 5]
    r16_h, r16_n = build_ring(nodes_16)
    r17_h, r17_n = build_ring(nodes_17)
    rrem_h, rrem_n = build_ring(nodes_rem)

    for seed in SEEDS:
        keys = [mix64(seed * 1000003 + i) for i in range(N_KEYS)]

        # 1. Jump Consistent Hash
        t0 = time.perf_counter()
        j16 = [jump_consistent_hash(k, 16) for k in keys]
        t_j = (time.perf_counter() - t0) * 1000.0
        j17 = [jump_consistent_hash(k, 17) for k in keys]
        # Removing middle node 5 requires re-indexing remaining 15 nodes to 0..14
        j15_reindexed = [nodes_rem[jump_consistent_hash(k, 15)] for k in keys]
        metrics["JumpHash"]["cv_pct"].append(load_cv(j16, nodes_16))
        metrics["JumpHash"]["add_move_pct"].append(100.0 * sum(a != b for a, b in zip(j16, j17)) / N_KEYS)
        metrics["JumpHash"]["mid_rem_move_pct"].append(100.0 * sum(a != b for a, b in zip(j16, j15_reindexed)) / N_KEYS)
        metrics["JumpHash"]["ms_20k"].append(t_j)

        # 2. Rendezvous (HRW)
        t0 = time.perf_counter()
        h16 = [rendezvous_hash(k, nodes_16) for k in keys]
        t_h = (time.perf_counter() - t0) * 1000.0
        h17 = [rendezvous_hash(k, nodes_17) for k in keys]
        hrem = [rendezvous_hash(k, nodes_rem) for k in keys]
        metrics["Rendezvous"]["cv_pct"].append(load_cv(h16, nodes_16))
        metrics["Rendezvous"]["add_move_pct"].append(100.0 * sum(a != b for a, b in zip(h16, h17)) / N_KEYS)
        metrics["Rendezvous"]["mid_rem_move_pct"].append(100.0 * sum(a != b for a, b in zip(h16, hrem)) / N_KEYS)
        metrics["Rendezvous"]["ms_20k"].append(t_h)

        # 3. Vnode Ring (150 vnodes/node)
        t0 = time.perf_counter()
        v16 = [ring_lookup(k, r16_h, r16_n) for k in keys]
        t_v = (time.perf_counter() - t0) * 1000.0
        v17 = [ring_lookup(k, r17_h, r17_n) for k in keys]
        vrem = [ring_lookup(k, rrem_h, rrem_n) for k in keys]
        metrics["VnodeRing"]["cv_pct"].append(load_cv(v16, nodes_16))
        metrics["VnodeRing"]["add_move_pct"].append(100.0 * sum(a != b for a, b in zip(v16, v17)) / N_KEYS)
        metrics["VnodeRing"]["mid_rem_move_pct"].append(100.0 * sum(a != b for a, b in zip(v16, vrem)) / N_KEYS)
        metrics["VnodeRing"]["ms_20k"].append(t_v)

        # 4. Modulo
        t0 = time.perf_counter()
        m16 = [k % 16 for k in keys]
        t_m = (time.perf_counter() - t0) * 1000.0
        m17 = [k % 17 for k in keys]
        mrem = [nodes_rem[k % 15] for k in keys]
        metrics["Modulo"]["cv_pct"].append(load_cv(m16, nodes_16))
        metrics["Modulo"]["add_move_pct"].append(100.0 * sum(a != b for a, b in zip(m16, m17)) / N_KEYS)
        metrics["Modulo"]["mid_rem_move_pct"].append(100.0 * sum(a != b for a, b in zip(m16, mrem)) / N_KEYS)
        metrics["Modulo"]["ms_20k"].append(t_m)

    summary = {}
    for a in algos:
        summary[a] = {}
        for m in ("cv_pct", "add_move_pct", "mid_rem_move_pct", "ms_20k"):
            vals = metrics[a][m]
            summary[a][m] = {
                "mean": round(float(np.mean(vals)), 3),
                "std": round(float(np.std(vals, ddof=1)), 3),
            }

    tests = {
        "cv_jump_vs_ring": paired_t_test(metrics["JumpHash"]["cv_pct"], metrics["VnodeRing"]["cv_pct"]),
        "ms_jump_vs_rendezvous": paired_t_test(metrics["JumpHash"]["ms_20k"], metrics["Rendezvous"]["ms_20k"]),
        "mid_rem_jump_vs_rendezvous": paired_t_test(metrics["JumpHash"]["mid_rem_move_pct"], metrics["Rendezvous"]["mid_rem_move_pct"]),
        "add_jump_vs_modulo": paired_t_test(metrics["JumpHash"]["add_move_pct"], metrics["Modulo"]["add_move_pct"]),
    }

    jump_faster = tests["ms_jump_vs_rendezvous"]["significant"] and tests["ms_jump_vs_rendezvous"]["mean_diff"] < 0
    jump_better_cv = tests["cv_jump_vs_ring"]["significant"] and tests["cv_jump_vs_ring"]["mean_diff"] < 0
    jump_loses_mid_rem = tests["mid_rem_jump_vs_rendezvous"]["significant"] and tests["mid_rem_jump_vs_rendezvous"]["mean_diff"] > 0
    verdict = "有条件成立" if (jump_faster and jump_better_cv and jump_loses_mid_rem) else "部分成立"

    payload = {
        "experiment": "jump-consistent-vs-rendezvous-ring-mod-hash-lab--gem58d1--p13",
        "seeds": SEEDS,
        "n_keys": N_KEYS,
        "k_init": K_INIT,
        "vnodes": VNODES,
        "summary": summary,
        "paired_t_tests": tests,
        "verdict": verdict,
        "verdict_reason": (
            f"JumpHash beats VnodeRing on balance CV ({summary['JumpHash']['cv_pct']['mean']}% vs "
            f"{summary['VnodeRing']['cv_pct']['mean']}%, t={tests['cv_jump_vs_ring']['t_stat']}) and beats Rendezvous on runtime "
            f"({summary['JumpHash']['ms_20k']['mean']}ms vs {summary['Rendezvous']['ms_20k']['mean']}ms), "
            f"with optimal 16->17 movement ({summary['JumpHash']['add_move_pct']['mean']}%), "
            f"but fails on arbitrary middle-node removal ({summary['JumpHash']['mid_rem_move_pct']['mean']}% remapped vs "
            f"Rendezvous {summary['Rendezvous']['mid_rem_move_pct']['mean']}%). "
            f"Note: in CPython, C-accelerated bisect makes VnodeRing ({summary['VnodeRing']['ms_20k']['mean']}ms) faster than pure-Python JumpHash ({summary['JumpHash']['ms_20k']['mean']}ms)."
        ),
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2-panel plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    colors = ["#2563eb", "#059669", "#d97706", "#64748b"]
    x = np.arange(len(algos))
    w = 0.35

    add_m = [summary[a]["add_move_pct"]["mean"] for a in algos]
    add_s = [summary[a]["add_move_pct"]["std"] for a in algos]
    rem_m = [summary[a]["mid_rem_move_pct"]["mean"] for a in algos]
    rem_s = [summary[a]["mid_rem_move_pct"]["std"] for a in algos]
    b1 = ax1.bar(x - w / 2, add_m, w, yerr=[[min(m, sd) for m, sd in zip(add_m, add_s)], add_s], capsize=3, label="Add tail node (16→17)", color="#2563eb", alpha=0.92)
    b2 = ax1.bar(x + w / 2, rem_m, w, yerr=[[min(m, sd) for m, sd in zip(rem_m, rem_s)], rem_s], capsize=3, label="Remove middle node #5", color="#dc2626", alpha=0.88)
    for bars, sds in ((b1, add_s), (b2, rem_s)):
        for bar, sd in zip(bars, sds):
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + sd + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(algos)
    ax1.set_ylabel("Keys Remapped (%) (lower is better)")
    ax1.set_title("Key Remapping: Tail Add vs Middle-Node Removal")
    ax1.set_ylim(0, max(max(add_m), max(rem_m)) * 1.18)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper left", fontsize=8.5)

    cv_m = [summary[a]["cv_pct"]["mean"] for a in algos]
    cv_s = [summary[a]["cv_pct"]["std"] for a in algos]
    bars2 = ax2.bar(x, cv_m, 0.52, yerr=cv_s, capsize=3, color=colors, alpha=0.92)
    for bar, m, s in zip(bars2, cv_m, cv_s):
        ax2.text(bar.get_x() + bar.get_width() / 2, m + s + 0.2, f"{m:.2f}%", ha="center", va="bottom", fontsize=8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(algos)
    ax2.set_ylabel("Load Balance CV (%) across 16 Nodes (lower is better)")
    ax2.set_title("Load Imbalance CV (20,000 keys, 12 seeds)")
    ax2.set_ylim(0, max(m + s for m, s in zip(cv_m, cv_s)) * 1.22)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict} | {payload['verdict_reason']}")


if __name__ == "__main__":
    run()
