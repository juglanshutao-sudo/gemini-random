#!/usr/bin/env python3
"""
P15 Exploratory R&D: DSU Path-Compression+Rank vs Rank-Only, Path-Compression-Only & Naive DSU
Batch: 20261231-gem-55a7 (gem55a7)

Falsifiable Hypothesis:
  H1 (Combined Optimizations): DSU with both path compression and union-by-rank (PC+Rank)
      performs statistically significantly fewer parent-pointer hops than Rank-Only and Naive DSU
      across Random Erdős-Rényi, Adversarial Deep-Chain, and Find-Heavy workloads
      (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201), while returning 100% identical
      connectedness answers.
  H2 (Path-Compression-Only Competitiveness): On Random and Find-Heavy workloads, Path-Compression-Only
      approaches PC+Rank closely, showing diminishing marginal benefit of union-by-rank when
      trees are already flattened by frequent finds.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(801, 813))  # 12 reproducible seeds
N_NODES = 1200
T_CRIT_DF11 = 2.201


class DSU:
    def __init__(self, n: int, use_rank: bool, use_pc: bool):
        self.parent = list(range(n))
        self.rank = [0] * n
        self.use_rank = use_rank
        self.use_pc = use_pc
        self.hops = 0

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            self.hops += 1
            root = self.parent[root]
        self.hops += 1  # root check
        if self.use_pc:
            cur = x
            while self.parent[cur] != root:
                nxt = self.parent[cur]
                self.parent[cur] = root
                cur = nxt
        return root

    def union(self, a: int, b: int):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.use_rank:
            if self.rank[ra] < self.rank[rb]:
                ra, rb = rb, ra
            self.parent[rb] = ra
            if self.rank[ra] == self.rank[rb]:
                self.rank[ra] += 1
        else:
            # Always attach ra under rb (adversarial-vulnerable without rank)
            self.parent[ra] = rb

    def connected(self, a: int, b: int) -> bool:
        return self.find(a) == self.find(b)


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    deterministic = var_d <= 1e-18
    se = math.sqrt(var_d / n) if not deterministic else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 2),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
        "deterministic": deterministic,
    }


def make_dsus():
    return {
        "pc_rank": DSU(N_NODES, True, True),
        "rank_only": DSU(N_NODES, True, False),
        "pc_only": DSU(N_NODES, False, True),
        "naive": DSU(N_NODES, False, False),
    }


def run_workload(name, ops_fn):
    hops = {m: [] for m in ["pc_rank", "rank_only", "pc_only", "naive"]}
    for seed in SEEDS:
        ops = ops_fn(seed)
        ref_ans = None
        for m, dsu in make_dsus().items():
            ans = []
            for kind, u, v in ops:
                if kind == "u":
                    dsu.union(u, v)
                else:
                    ans.append(dsu.connected(u, v))
            if ref_ans is None:
                ref_ans = ans
            else:
                assert ans == ref_ans, f"Connectivity mismatch in {name}/{m}"
            hops[m].append(dsu.hops)

    summary = {
        m: {
            "mean_hops": round(float(np.mean(v)), 1),
            "std_hops": round(float(np.std(v, ddof=1)), 1),
        }
        for m, v in hops.items()
    }
    tests = {
        "pc_rank_vs_rank_only": paired_t_df11(hops["pc_rank"], hops["rank_only"]),
        "pc_rank_vs_pc_only": paired_t_df11(hops["pc_rank"], hops["pc_only"]),
        "pc_rank_vs_naive": paired_t_df11(hops["pc_rank"], hops["naive"]),
    }
    return {"workload": name, "summary": summary, "paired_t_tests": tests}


def gen_random_er(seed):
    rng = random.Random(seed)
    ops = []
    for _ in range(1800):
        ops.append(("u", rng.randrange(N_NODES), rng.randrange(N_NODES)))
    for _ in range(3000):
        ops.append(("q", rng.randrange(N_NODES), rng.randrange(N_NODES)))
    return ops


def gen_adversarial_chain(seed):
    rng = random.Random(seed)
    perm = list(range(N_NODES))
    rng.shuffle(perm)
    ops = []
    # Union chain: union(perm[i], perm[i+1]) creates depth N in naive DSU
    for i in range(N_NODES - 1):
        ops.append(("u", perm[i], perm[i + 1]))
    # Query deep leaves repeatedly
    for _ in range(1500):
        u = perm[rng.randrange(0, 60)]
        v = perm[rng.randrange(N_NODES - 60, N_NODES)]
        ops.append(("q", u, v))
    return ops


def gen_find_heavy(seed):
    rng = random.Random(seed)
    ops = []
    for _ in range(1000):
        ops.append(("u", rng.randrange(N_NODES), rng.randrange(N_NODES)))
    for _ in range(6000):
        ops.append(("q", rng.randrange(N_NODES), rng.randrange(N_NODES)))
    return ops


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    w1 = run_workload("random_erdos_renyi", gen_random_er)
    w2 = run_workload("adversarial_deep_chain", gen_adversarial_chain)
    w3 = run_workload("find_heavy_queries", gen_find_heavy)

    h1_pass = all(
        w["paired_t_tests"]["pc_rank_vs_rank_only"]["sig_005"]
        and w["paired_t_tests"]["pc_rank_vs_rank_only"]["mean_diff"] < 0
        and w["paired_t_tests"]["pc_rank_vs_naive"]["sig_005"]
        and w["paired_t_tests"]["pc_rank_vs_naive"]["mean_diff"] < 0
        for w in (w1, w2, w3)
    )
    h2_pc_only_competitive = (
        w1["summary"]["pc_only"]["mean_hops"] < w1["summary"]["rank_only"]["mean_hops"]
        and w3["summary"]["pc_only"]["mean_hops"] < w3["summary"]["rank_only"]["mean_hops"]
        and w3["summary"]["pc_only"]["mean_hops"] <= w3["summary"]["pc_rank"]["mean_hops"] * 1.10
    )
    verdict = "成立" if h1_pass else "部分成立"

    results = {
        "project_id": "dsu-pathcomp-vs-naive-rankonly-bfs-conn-lab--gem55a7--p15",
        "batch_id": "20261231-gem-55a7",
        "seeds": SEEDS,
        "n_nodes": N_NODES,
        "metric_note": "hops counts root-finding parent-pointer traversals (excluding second-pass path-compression writes); all 4 baselines are DSU optimization ablations.",
        "verdict": verdict,
        "h1_all_pass": h1_pass,
        "h2_pc_only_competitive": h2_pc_only_competitive,
        "workloads": [w1, w2, w3],
    }

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["pc_rank", "pc_only", "rank_only", "naive"]
    labels = ["PC + Rank", "PC Only", "Rank Only", "Naive"]
    colors = ["#2563eb", "#059669", "#d97706", "#ef4444"]
    titles = [
        "Workload 1: Random ER\n(1.8k Unions + 3k Finds)",
        "Workload 2: Adversarial Chain\n(Log Scale, Deep Union)",
        "Workload 3: Find-Heavy\n(1k Unions + 6k Finds)",
    ]
    for idx, (ax, wk, title) in enumerate(zip(axes, [w1, w2, w3], titles)):
        means = [wk["summary"][m]["mean_hops"] / 1000.0 for m in methods]
        stds = [wk["summary"][m]["std_hops"] / 1000.0 for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Parent-Pointer Hops (×1,000)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        if idx == 1:
            ax.set_yscale("log")
            ymax = max(m + sd for m, sd in zip(means, stds)) * 3.2
            ax.set_ylim(1.0, ymax)
            for bar, m_val, sd_val in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2.0, (m_val + sd_val) * 1.18,
                        f"{m_val:.1f}k", ha="center", va="bottom", fontsize=9, fontweight="bold")
        else:
            ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 1.0
            ax.set_ylim(0, ymax)
            for bar, m_val, sd_val in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                        f"{m_val:.1f}k", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P15 Disjoint Set Union Pointer Hops (N={N_NODES:,}, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P15 DONE | verdict={verdict} | h1={h1_pass}")
    for wk in [w1, w2, w3]:
        s = wk["summary"]
        print(f"  {wk['workload']}: PC+R={s['pc_rank']['mean_hops']} PC={s['pc_only']['mean_hops']} "
              f"Rank={s['rank_only']['mean_hops']} Naive={s['naive']['mean_hops']} | "
              f"t(PCR-Rank)={wk['paired_t_tests']['pc_rank_vs_rank_only']['t_stat']}")


if __name__ == "__main__":
    main()
