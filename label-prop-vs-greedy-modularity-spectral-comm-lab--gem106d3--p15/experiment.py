#!/usr/bin/env python3
"""
Exploratory R&D Lab P15:
Asynchronous Label Propagation (LPA) vs Greedy Modularity vs Recursive Spectral Bisection vs Random Partition.

Evaluates 4 community detection algorithms across 12 seeds on:
- Planted-partition Stochastic Block Model (SBM, n=120, k=4 communities) at mixing mu in {0.10, 0.25, 0.40}
- Ring-of-Cliques (8 cliques of size 10 = 80 nodes)
Metrics: Normalized Mutual Information (NMI), Newman-Girvan Modularity Q, Runtime (ms).
Paired t-tests (df=11, t_crit=2.201) and honest official verdict.
"""

from __future__ import annotations

import json
import math
import random
import statistics
import time
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = list(range(401, 413))  # 12 seeds
T_CRIT_11 = 2.201


def gen_sbm(n_per_comm: int, k: int, mu: float, avg_deg: float, seed: int) -> Tuple[List[List[int]], List[int]]:
    rng = random.Random(seed)
    n = n_per_comm * k
    truth = [i // n_per_comm for i in range(n)]
    p_in = min(0.95, avg_deg * (1.0 - mu) / max(1, n_per_comm - 1))
    p_out = min(0.95, avg_deg * mu / max(1, n - n_per_comm))
    adj: List[List[int]] = [[] for _ in range(n)]
    for u in range(n):
        for v in range(u + 1, n):
            p = p_in if truth[u] == truth[v] else p_out
            if rng.random() < p:
                adj[u].append(v)
                adj[v].append(u)
    return adj, truth


def gen_ring_of_cliques(num_cliques: int = 8, clique_size: int = 10, seed: int = 0) -> Tuple[List[List[int]], List[int]]:
    rng = random.Random(seed)
    n = num_cliques * clique_size
    truth = [i // clique_size for i in range(n)]
    adj: List[List[int]] = [[] for _ in range(n)]
    for c in range(num_cliques):
        base = c * clique_size
        for i in range(clique_size):
            for j in range(i + 1, clique_size):
                adj[base + i].append(base + j)
                adj[base + j].append(base + i)
        # Connect clique c to clique (c+1) % num_cliques via 2 random bridge edges
        nxt = ((c + 1) % num_cliques) * clique_size
        for _ in range(2):
            u = base + rng.randrange(clique_size)
            v = nxt + rng.randrange(clique_size)
            if v not in adj[u]:
                adj[u].append(v)
                adj[v].append(u)
    return adj, truth


def modularity(adj: List[List[int]], labels: List[int]) -> float:
    n = len(adj)
    degs = [len(adj[u]) for u in range(n)]
    two_m = sum(degs)
    if two_m == 0:
        return 0.0
    q = 0.0
    comm_deg: Dict[int, int] = Counter()
    comm_in: Dict[int, int] = Counter()
    for u in range(n):
        cu = labels[u]
        comm_deg[cu] += degs[u]
        for v in adj[u]:
            if labels[v] == cu:
                comm_in[cu] += 1
    for c, deg_sum in comm_deg.items():
        q += (comm_in[c] / two_m) - (deg_sum / two_m) ** 2
    return q


def nmi_score(truth: List[int], pred: List[int]) -> float:
    n = len(truth)
    if n == 0:
        return 0.0
    c_true = Counter(truth)
    c_pred = Counter(pred)
    c_joint = Counter(zip(truth, pred))
    h_true = -sum((v / n) * math.log(v / n) for v in c_true.values() if v > 0)
    h_pred = -sum((v / n) * math.log(v / n) for v in c_pred.values() if v > 0)
    if h_true + h_pred == 0:
        return 1.0
    mi = 0.0
    for (t, p), cnt in c_joint.items():
        mi += (cnt / n) * math.log((cnt * n) / (c_true[t] * c_pred[p]))
    return max(0.0, min(1.0, 2.0 * mi / (h_true + h_pred)))


def detect_lpa_async(adj: List[List[int]], seed: int, max_iter: int = 40) -> List[int]:
    rng = random.Random(seed)
    n = len(adj)
    labels = list(range(n))
    order = list(range(n))
    for _ in range(max_iter):
        rng.shuffle(order)
        changed = False
        for u in order:
            nbrs = adj[u]
            if not nbrs:
                continue
            counts = Counter(labels[v] for v in nbrs)
            max_c = max(counts.values())
            best = [lbl for lbl, cnt in counts.items() if cnt == max_c]
            if labels[u] not in best:
                labels[u] = rng.choice(best)
                changed = True
        if not changed:
            break
    return labels


def detect_greedy_modularity(adj: List[List[int]]) -> List[int]:
    """Clauset-Newman-Moore style greedy agglomerative modularity maximization."""
    n = len(adj)
    degs = [len(adj[u]) for u in range(n)]
    two_m = float(sum(degs))
    if two_m == 0:
        return list(range(n))

    comm_nodes: Dict[int, List[int]] = {u: [u] for u in range(n)}
    comm_deg: Dict[int, int] = {u: degs[u] for u in range(n)}
    # e_ij stores undirected edge count * 2 between distinct communities i < j
    e_map: Dict[Tuple[int, int], int] = Counter()
    for u in range(n):
        for v in adj[u]:
            if u < v:
                e_map[(u, v)] += 2

    while True:
        best_dq = 1e-12
        best_pair = None
        for (c1, c2), e12 in e_map.items():
            dq = (e12 / two_m) - 2.0 * (comm_deg[c1] / two_m) * (comm_deg[c2] / two_m)
            if dq > best_dq:
                best_dq = dq
                best_pair = (c1, c2)
        if best_pair is None:
            break
        c1, c2 = best_pair
        # Merge c2 into c1
        comm_nodes[c1].extend(comm_nodes.pop(c2))
        comm_deg[c1] += comm_deg.pop(c2)
        new_e: Dict[Tuple[int, int], int] = Counter()
        for (a, b), cnt in e_map.items():
            if (a == c1 and b == c2) or (a == c2 and b == c1):
                continue
            na = c1 if a == c2 else a
            nb = c1 if b == c2 else b
            if na > nb:
                na, nb = nb, na
            new_e[(na, nb)] += cnt
        e_map = new_e

    labels = [0] * n
    for cid, nodes in enumerate(comm_nodes.values()):
        for u in nodes:
            labels[u] = cid
    return labels


def detect_spectral_recursive(adj: List[List[int]], target_k: int) -> List[int]:
    """Recursive Fiedler normalized Laplacian bisection into target_k communities."""
    n = len(adj)
    groups: List[List[int]] = [list(range(n))]

    while len(groups) < target_k:
        # Split the largest group with size >= 4
        groups.sort(key=len, reverse=True)
        g = groups[0]
        if len(g) < 4:
            break
        m = len(g)
        idx_map = {u: i for i, u in enumerate(g)}
        A = np.zeros((m, m), dtype=float)
        for u in g:
            iu = idx_map[u]
            for v in adj[u]:
                iv = idx_map.get(v)
                if iv is not None:
                    A[iu, iv] = 1.0
        deg = A.sum(axis=1)
        inv_sqrt = np.where(deg > 0, 1.0 / np.sqrt(np.maximum(deg, 1e-12)), 0.0)
        L_sym = np.eye(m) - (inv_sqrt[:, None] * A * inv_sqrt[None, :])
        _, evecs = np.linalg.eigh(L_sym)
        fiedler = evecs[:, 1]
        med = float(np.median(fiedler))
        left = [g[i] for i in range(m) if fiedler[i] <= med]
        right = [g[i] for i in range(m) if fiedler[i] > med]
        if not left or not right:
            half = m // 2
            left, right = g[:half], g[half:]
        groups = [left, right] + groups[1:]

    labels = [0] * n
    for cid, g in enumerate(groups):
        for u in g:
            labels[u] = cid
    return labels


def detect_random(n: int, k: int, seed: int) -> List[int]:
    rng = random.Random(seed + 777)
    return [rng.randrange(k) for _ in range(n)]


def paired_t(a: List[float], b: List[float]) -> Tuple[float, float]:
    diffs = [x - y for x, y in zip(a, b)]
    m = statistics.mean(diffs)
    s = statistics.stdev(diffs)
    return m, (m / (s / math.sqrt(len(diffs))) if s > 0 else (float("inf") if m != 0 else 0.0))


def run_experiment() -> dict:
    regimes = [
        ("sbm_mu010", lambda s: (gen_sbm(30, 4, 0.10, 12.0, s), 4)),
        ("sbm_mu025", lambda s: (gen_sbm(30, 4, 0.25, 12.0, s), 4)),
        ("sbm_mu040", lambda s: (gen_sbm(30, 4, 0.40, 12.0, s), 4)),
        ("ring_cliques", lambda s: (gen_ring_of_cliques(8, 10, s), 8)),
    ]
    methods = ["lpa_async", "greedy_modularity", "spectral_recursive", "random_partition"]
    results: Dict[str, dict] = {"regimes": {}, "seeds": SEEDS}

    for rname, gen_fn in regimes:
        raw: Dict[str, Dict[str, List[float]]] = {
            m: {"nmi": [], "modularity": [], "time_ms": []} for m in methods
        }
        for seed in SEEDS:
            (adj, truth), k = gen_fn(seed * 31 + len(rname))
            n = len(adj)

            t0 = time.perf_counter()
            lbl_lpa = detect_lpa_async(adj, seed)
            t1 = time.perf_counter()
            lbl_gm = detect_greedy_modularity(adj)
            t2 = time.perf_counter()
            lbl_sp = detect_spectral_recursive(adj, k)
            t3 = time.perf_counter()
            lbl_rn = detect_random(n, k, seed * 31 + len(rname) * 13)
            t4 = time.perf_counter()

            for m, lbl, dt in [
                ("lpa_async", lbl_lpa, (t1 - t0) * 1000.0),
                ("greedy_modularity", lbl_gm, (t2 - t1) * 1000.0),
                ("spectral_recursive", lbl_sp, (t3 - t2) * 1000.0),
                ("random_partition", lbl_rn, (t4 - t3) * 1000.0),
            ]:
                raw[m]["nmi"].append(nmi_score(truth, lbl))
                raw[m]["modularity"].append(modularity(adj, lbl))
                raw[m]["time_ms"].append(dt)

        summary = {}
        for m in methods:
            summary[m] = {
                "nmi_mean": round(statistics.mean(raw[m]["nmi"]), 4),
                "nmi_std": round(statistics.stdev(raw[m]["nmi"]), 4),
                "modularity_mean": round(statistics.mean(raw[m]["modularity"]), 4),
                "modularity_std": round(statistics.stdev(raw[m]["modularity"]), 4),
                "time_ms_mean": round(statistics.mean(raw[m]["time_ms"]), 4),
                "time_ms_std": round(statistics.stdev(raw[m]["time_ms"]), 4),
            }
        results["regimes"][rname] = {"summary": summary, "raw": raw}

    # Hypothesis evaluation
    r010 = results["regimes"]["sbm_mu010"]["raw"]
    r040 = results["regimes"]["sbm_mu040"]["raw"]

    lpa_nmi_010 = statistics.mean(r010["lpa_async"]["nmi"])
    lpa_nmi_040 = statistics.mean(r040["lpa_async"]["nmi"])
    sp_nmi_040 = statistics.mean(r040["spectral_recursive"]["nmi"])
    gm_nmi_040 = statistics.mean(r040["greedy_modularity"]["nmi"])

    speedup_vs_gm = statistics.mean(r010["greedy_modularity"]["time_ms"]) / max(1e-6, statistics.mean(r010["lpa_async"]["time_ms"]))
    speedup_vs_sp = statistics.mean(r010["spectral_recursive"]["time_ms"]) / max(1e-6, statistics.mean(r010["lpa_async"]["time_ms"]))
    _, t_speed_gm = paired_t(r010["greedy_modularity"]["time_ms"], r010["lpa_async"]["time_ms"])
    _, t_collapse_vs_sp = paired_t(r040["spectral_recursive"]["nmi"], r040["lpa_async"]["nmi"])
    _, t_collapse_vs_gm = paired_t(r040["greedy_modularity"]["nmi"], r040["lpa_async"]["nmi"])

    cond_fast = (speedup_vs_gm >= 3.0) and (t_speed_gm > T_CRIT_11)
    cond_low_mu = lpa_nmi_010 >= 0.85
    cond_high_mu_collapse = (sp_nmi_040 - lpa_nmi_040 > 0.15) and (t_collapse_vs_sp > T_CRIT_11)

    if cond_fast and cond_low_mu and cond_high_mu_collapse:
        verdict = "成立"
    elif cond_fast and cond_low_mu:
        verdict = "有条件成立"
    elif cond_fast or cond_low_mu:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results["hypothesis_test"] = {
        "lpa_nmi_mu010": round(lpa_nmi_010, 4),
        "lpa_nmi_mu040": round(lpa_nmi_040, 4),
        "spectral_nmi_mu040": round(sp_nmi_040, 4),
        "greedy_nmi_mu040": round(gm_nmi_040, 4),
        "lpa_speedup_vs_greedy_mu010": round(speedup_vs_gm, 2),
        "lpa_speedup_vs_spectral_mu010": round(speedup_vs_sp, 2),
        "t_stat_time_greedy_minus_lpa": round(t_speed_gm, 3),
        "t_stat_nmi_spectral_minus_lpa_mu040": round(t_collapse_vs_sp, 3),
        "t_stat_nmi_greedy_minus_lpa_mu040": round(t_collapse_vs_gm, 3),
        "df": 11,
        "t_crit_alpha005": T_CRIT_11,
        "cond_fast_ge_3x": cond_fast,
        "cond_low_mu_nmi_ge_085": cond_low_mu,
        "cond_high_mu_collapse": cond_high_mu_collapse,
        "official_verdict": verdict,
    }
    return results


def make_plot(res: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=160)
    r_keys = ["sbm_mu010", "sbm_mu025", "sbm_mu040", "ring_cliques"]
    r_lbls = ["SBM\nmu=0.10", "SBM\nmu=0.25", "SBM\nmu=0.40", "Ring of\nCliques"]
    styles = [
        ("lpa_async", "Async LPA", "#2563eb", "o"),
        ("greedy_modularity", "Greedy Mod", "#dc2626", "s"),
        ("spectral_recursive", "Spectral", "#059669", "^"),
        ("random_partition", "Random", "#64748b", "x"),
    ]

    # Panel 1: NMI across regimes
    ax = axes[0]
    x = np.arange(len(r_keys))
    for m, lbl, col, mk in styles:
        ys = [res["regimes"][rk]["summary"][m]["nmi_mean"] for rk in r_keys]
        es = [res["regimes"][rk]["summary"][m]["nmi_std"] for rk in r_keys]
        ax.errorbar(x, ys, yerr=es, label=lbl, color=col, marker=mk, linewidth=2, capsize=3)
    ax.set_xticks(x)
    ax.set_xticklabels(r_lbls, fontsize=8.5)
    ax.set_ylim(-0.05, 1.08)
    ax.set_ylabel("Normalized Mutual Information (NMI)")
    ax.set_title("A. Community Recovery Accuracy (NMI)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(fontsize=8, loc="lower left")

    # Panel 2: Modularity Q across regimes
    ax = axes[1]
    w = 0.2
    for idx, (m, lbl, col, _) in enumerate(styles):
        ys = [res["regimes"][rk]["summary"][m]["modularity_mean"] for rk in r_keys]
        ax.bar(x + (idx - 1.5) * w, ys, width=w, label=lbl, color=col, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(r_lbls, fontsize=8.5)
    ax.set_ylabel("Newman-Girvan Modularity Q")
    ax.set_title("B. Modularity Q Across Regimes")
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax.set_ylim(-0.06, 1.05)
    ax.legend(fontsize=8, loc="upper left", ncol=2)

    # Panel 3: Runtime (log ms) on SBM mu=0.10
    ax = axes[2]
    s010 = res["regimes"]["sbm_mu010"]["summary"]
    m_keys = ["lpa_async", "greedy_modularity", "spectral_recursive", "random_partition"]
    m_lbls = ["Async\nLPA", "Greedy\nMod", "Spectral\nBisect", "Random"]
    cols = ["#2563eb", "#dc2626", "#059669", "#64748b"]
    vals = [max(0.01, s010[m]["time_ms_mean"]) for m in m_keys]
    bars = ax.bar(np.arange(4), vals, color=cols, alpha=0.9)
    ax.set_yscale("log")
    for b_bar, v in zip(bars, vals):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2, v * 1.18, f"{v:.2f}ms", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(np.arange(4))
    ax.set_xticklabels(m_lbls, fontsize=8.5)
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.set_title("C. Runtime on SBM mu=0.10 (12 Seeds)")
    ax.set_ylim(0.01, max(vals) * 2.5)
    ax.grid(True, axis="y", which="both", linestyle="--", alpha=0.35)

    v_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}.get(res["hypothesis_test"]["official_verdict"], "UNKNOWN")
    fig.suptitle(
        f"Community Detection Benchmark (12 Seeds) — Verdict: {v_en}",
        fontsize=11, fontweight="bold"
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    res = run_experiment()
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(res, out_dir / "benchmark_plot.png")
    ht = res["hypothesis_test"]
    print(
        f"P15_DONE: verdict={ht['official_verdict']} | "
        f"LPA_NMI(0.10)={ht['lpa_nmi_mu010']} LPA_NMI(0.40)={ht['lpa_nmi_mu040']} "
        f"Spectral_NMI(0.40)={ht['spectral_nmi_mu040']} Greedy_NMI(0.40)={ht['greedy_nmi_mu040']} | "
        f"speedup_vs_gm={ht['lpa_speedup_vs_greedy_mu010']}x"
    )


if __name__ == "__main__":
    main()
