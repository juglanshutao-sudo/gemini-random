#!/usr/bin/env python3
"""Exploratory R&D P13: Rendezvous (HRW) Hashing vs Modulo, Consistent Hash Ring (VNodes) & Jump Consistent Hash (gem100x6-p13).

Falsifiable Hypothesis:
  When removing 1 arbitrary non-tail node from N=16 backends across K=10,000 keys (12 seeds),
  Rendezvous (HRW) Hashing achieves near-minimal key remapping (~1/N = 6.25%, within ±1% of theoretical)
  and lower load CV than a 16-vnode Consistent Hash Ring, while Modulo Hashing remaps >85% of keys;
  however, Jump Consistent Hash (which only supports tail-indexed shrink) forces >35% remapping if an
  interior node is removed and indices are compacted, whereas HRW pays O(N) hash evaluations per lookup.
"""

from __future__ import annotations

import bisect
import hashlib
import json
import math
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [3007 + i * 43 for i in range(12)]
N_NODES = 16
N_KEYS = 10000
VNODES = 16
T_CRIT_DF11 = 2.201


def h64(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "big")


def jump_consistent_hash(key: int, num_buckets: int) -> int:
    b = -1
    j = 0
    while j < num_buckets:
        b = j
        key = ((key * 2862933555777941757) + 1) & 0xFFFFFFFFFFFFFFFF
        j = int((b + 1) * (float(1 << 31) / float((key >> 33) + 1)))
    return b


def build_ring(nodes: list[str], vnodes: int) -> tuple[list[int], list[str]]:
    pts = []
    for n in nodes:
        for v in range(vnodes):
            pts.append((h64(f"{n}#v{v}"), n))
    pts.sort(key=lambda x: x[0])
    return [p[0] for p in pts], [p[1] for p in pts]


def ring_lookup(keys_ring: list[int], owners: list[str], kh: int) -> str:
    idx = bisect.bisect_left(keys_ring, kh)
    if idx == len(keys_ring):
        idx = 0
    return owners[idx]


def hrw_lookup(nodes: list[str], k: str) -> str:
    best_n = nodes[0]
    best_w = -1
    for n in nodes:
        w = h64(f"{n}|{k}")
        if w > best_w:
            best_w = w
            best_n = n
    return best_n


def load_cv(assigns: list[str], nodes: list[str]) -> float:
    cnts = {n: 0 for n in nodes}
    for a in assigns:
        cnts[a] += 1
    vals = np.array(list(cnts.values()), dtype=float)
    return float(np.std(vals, ddof=1) / np.mean(vals) * 100.0)


def paired_t(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = sum(diffs) / len(diffs)
    var = sum((d - mean_d) ** 2 for d in diffs) / (len(diffs) - 1)
    if var == 0.0:
        return {"mean_diff": mean_d, "t_stat": 0.0, "deterministic": True, "significant": abs(mean_d) > 0}
    t = mean_d / math.sqrt(var / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t, "deterministic": False, "significant": abs(t) > T_CRIT_DF11}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    algos = ["Rendezvous_HRW", "Ring_16VNodes", "JumpHash_Compact", "Modulo"]
    disrupt_interior = {a: [] for a in algos}
    cv_before = {a: [] for a in algos}

    for s in SEEDS:
        nodes = [f"node-{i:02d}" for i in range(N_NODES)]
        remove_idx = 5  # interior node removal
        nodes_after = [n for i, n in enumerate(nodes) if i != remove_idx]
        keys = [f"k-{s}-{i}" for i in range(N_KEYS)]
        key_hashes = [h64(k) for k in keys]

        # 1. Rendezvous HRW
        a1_before = [hrw_lookup(nodes, k) for k in keys]
        a1_after = [hrw_lookup(nodes_after, k) for k in keys]

        # 2. Consistent Hash Ring (16 vnodes)
        rk1, ro1 = build_ring(nodes, VNODES)
        rk2, ro2 = build_ring(nodes_after, VNODES)
        a2_before = [ring_lookup(rk1, ro1, kh) for kh in key_hashes]
        a2_after = [ring_lookup(rk2, ro2, kh) for kh in key_hashes]

        # 3. Jump Consistent Hash (requires compacting 0..N-2 when interior node is removed)
        a3_before = [nodes[jump_consistent_hash(kh, N_NODES)] for kh in key_hashes]
        a3_after = [nodes_after[jump_consistent_hash(kh, N_NODES - 1)] for kh in key_hashes]

        # 4. Modulo
        a4_before = [nodes[kh % N_NODES] for kh in key_hashes]
        a4_after = [nodes_after[kh % (N_NODES - 1)] for kh in key_hashes]

        for name, bef, aft in (
            ("Rendezvous_HRW", a1_before, a1_after),
            ("Ring_16VNodes", a2_before, a2_after),
            ("JumpHash_Compact", a3_before, a3_after),
            ("Modulo", a4_before, a4_after),
        ):
            moved = sum(1 for x, y in zip(bef, aft) if x != y) / N_KEYS * 100.0
            disrupt_interior[name].append(moved)
            cv_before[name].append(load_cv(bef, nodes))

    summary = {
        a: {
            "disruption_pct_mean": float(np.mean(disrupt_interior[a])),
            "disruption_pct_std": float(np.std(disrupt_interior[a], ddof=1)),
            "load_cv_pct_mean": float(np.mean(cv_before[a])),
            "load_cv_pct_std": float(np.std(cv_before[a], ddof=1)),
        } for a in algos
    }
    stats = {
        "disruption_HRW_vs_Modulo": paired_t(disrupt_interior["Rendezvous_HRW"], disrupt_interior["Modulo"]),
        "disruption_HRW_vs_JumpCompact": paired_t(disrupt_interior["Rendezvous_HRW"], disrupt_interior["JumpHash_Compact"]),
        "load_cv_HRW_vs_Ring16": paired_t(cv_before["Rendezvous_HRW"], cv_before["Ring_16VNodes"]),
    }

    theo = 100.0 / N_NODES
    hrw_d = summary["Rendezvous_HRW"]["disruption_pct_mean"]
    mod_d = summary["Modulo"]["disruption_pct_mean"]
    jmp_d = summary["JumpHash_Compact"]["disruption_pct_mean"]
    hrw_cv = summary["Rendezvous_HRW"]["load_cv_pct_mean"]
    ring_cv = summary["Ring_16VNodes"]["load_cv_pct_mean"]

    ok_hrw = abs(hrw_d - theo) <= 1.0
    ok_mod = mod_d > 85.0
    ok_jmp = jmp_d > 35.0
    ok_cv = hrw_cv < ring_cv and stats["load_cv_HRW_vs_Ring16"]["significant"]

    if ok_hrw and ok_mod and ok_jmp and ok_cv:
        verdict = "成立"
    elif ok_hrw and ok_mod:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "rendezvous-hrw-vs-modulo-ring-jump-hash-lab--gem100x6--p13",
        "nodes": N_NODES,
        "keys": N_KEYS,
        "vnodes": VNODES,
        "seeds": len(SEEDS),
        "theoretical_min_disruption_pct": theo,
        "t_crit_df11": T_CRIT_DF11,
        "summary": summary,
        "paired_t": stats,
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6), dpi=130)
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    short = ["HRW", "Ring(16v)", "Jump(comp)", "Modulo"]
    x = np.arange(len(algos))

    d_means = [summary[a]["disruption_pct_mean"] for a in algos]
    d_stds = [summary[a]["disruption_pct_std"] for a in algos]
    bars1 = ax1.bar(x, d_means, yerr=d_stds, capsize=4, color=colors, alpha=0.9)
    ax1.axhline(theo, color="#0f172a", linestyle="--", linewidth=1.2, label=f"Theoretical 1/N ({theo:.2f}%)")
    for b, m in zip(bars1, d_means):
        ax1.text(b.get_x() + b.get_width() / 2, m + max(d_stds) + 2.5, f"{m:.1f}%", ha="center", va="bottom", fontsize=9)
    ax1.set_xticks(x); ax1.set_xticklabels(short)
    ax1.set_ylabel("Remapped Keys on Interior Node Removal (%)")
    ax1.set_title("Key Disruption (Lower is Better)")
    ax1.set_ylim(0, max(d_means) * 1.18)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="upper left", fontsize=8)

    c_means = [summary[a]["load_cv_pct_mean"] for a in algos]
    c_stds = [summary[a]["load_cv_pct_std"] for a in algos]
    bars2 = ax2.bar(x, c_means, yerr=c_stds, capsize=4, color=colors, alpha=0.9)
    for b, m in zip(bars2, c_means):
        ax2.text(b.get_x() + b.get_width() / 2, m + max(c_stds) + 1.0, f"{m:.1f}%", ha="center", va="bottom", fontsize=9)
    ax2.set_xticks(x); ax2.set_xticklabels(short)
    ax2.set_ylabel("Load Balance CV (%)")
    ax2.set_title("Load Imbalance CV (Lower is Better)")
    ax2.set_ylim(0, max(c_means) * 1.22)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle(f"Rendezvous (HRW) vs Ring / Jump / Modulo Hashing (N={N_NODES}, K={N_KEYS}) — Verdict: {verdict_en}", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(f"P13 PASS | verdict={verdict} | hrw_d={hrw_d:.2f}% jmp_d={jmp_d:.2f}% mod_d={mod_d:.2f}% | hrw_cv={hrw_cv:.2f}% ring_cv={ring_cv:.2f}%")


if __name__ == "__main__":
    main()
