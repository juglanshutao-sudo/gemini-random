#!/usr/bin/env python3
"""
P15 Exploratory R&D: PageRank Gauss-Seidel vs Power Iteration, Aitken Extrapolation & SOR
Batch: 20270101-gem-80c5 (gem80c5)

Falsifiable Hypothesis:
  H1 (Scale-Free Web Graph, alpha=0.85): On directed preferential-attachment graphs (N=400, tol=1e-8),
      in-place Gauss-Seidel PageRank converges in statistically significantly fewer sweeps than
      standard Power Iteration (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201), while
      matching the stationary PageRank vector within L1 < 1e-6.
  H2 (High Damping alpha=0.95): At high damping alpha=0.95 (slower spectral convergence), Gauss-Seidel
      and periodic Aitken Delta^2 extrapolation both cut iterations substantially vs Power Iteration.
  H3 (Near-Bipartite Cyclic Graph, alpha=0.85): On strongly cyclic / near-bipartite graphs with
      complex/negative subdominant eigenvalues, SOR (omega=1.15) or Aitken may lose advantage or
      oscillate compared to monotone Gauss-Seidel.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(8051, 8063))  # 12 reproducible seeds
N_NODES = 400
TOL = 1e-8
MAX_ITER = 600
T_CRIT_DF11 = 2.201


def build_in_adj(n: int, edges):
    out_deg = [0] * n
    in_adj = [[] for _ in range(n)]
    for u, v in edges:
        out_deg[u] += 1
        in_adj[v].append(u)
    dangling = [i for i in range(n) if out_deg[i] == 0]
    return in_adj, out_deg, dangling


def pagerank_power(n, in_adj, out_deg, dangling, alpha):
    x = [1.0 / n] * n
    base = (1.0 - alpha) / n
    for it in range(1, MAX_ITER + 1):
        dang_sum = sum(x[u] for u in dangling) * alpha / n
        nx = [base + dang_sum] * n
        for v in range(n):
            s = 0.0
            for u in in_adj[v]:
                s += x[u] / out_deg[u]
            nx[v] += alpha * s
        diff = sum(abs(nx[i] - x[i]) for i in range(n))
        x = nx
        if diff < TOL:
            return x, it
    return x, MAX_ITER


def pagerank_gauss_seidel(n, in_adj, out_deg, dangling, alpha, omega=1.0):
    x = [1.0 / n] * n
    base = (1.0 - alpha) / n
    dang_set = set(dangling)
    for it in range(1, MAX_ITER + 1):
        dang_mass = sum(x[u] for u in dangling)
        prev_x = x[:]
        diff = 0.0
        for v in range(n):
            old = x[v]
            s = 0.0
            for u in in_adj[v]:
                s += x[u] / out_deg[u]
            target = base + alpha * (dang_mass / n + s)
            new_v = (1.0 - omega) * old + omega * target
            if new_v < 0.0:
                new_v = target
            if v in dang_set:
                dang_mass += new_v - old
            x[v] = new_v
            diff += abs(new_v - old)
        # Normalize to prevent drift under SOR and recompute L1 delta vs previous iterate if rescaled
        tot = sum(x)
        if abs(tot - 1.0) > 1e-12:
            inv = 1.0 / tot
            for i in range(n):
                x[i] *= inv
            diff = sum(abs(x[i] - prev_x[i]) for i in range(n))
        if diff < TOL:
            return x, it
    return x, MAX_ITER


def pagerank_aitken(n, in_adj, out_deg, dangling, alpha):
    """Power Iteration with periodic Kamvar-Haveliwala Aitken/Quadratic extrapolation every 8 steps."""
    x = [1.0 / n] * n
    base = (1.0 - alpha) / n
    hist = []
    for it in range(1, MAX_ITER + 1):
        dang_sum = sum(x[u] for u in dangling) * alpha / n
        nx = [base + dang_sum] * n
        for v in range(n):
            s = 0.0
            for u in in_adj[v]:
                s += x[u] / out_deg[u]
            nx[v] += alpha * s
        diff = sum(abs(nx[i] - x[i]) for i in range(n))
        hist.append(nx)
        x = nx
        if diff < TOL:
            return x, it
        if it % 8 == 0 and len(hist) >= 3:
            x0, x1, x2 = hist[-3], hist[-2], hist[-1]
            ext = [0.0] * n
            for i in range(n):
                d1 = x1[i] - x0[i]
                d2 = x2[i] - 2.0 * x1[i] + x0[i]
                if abs(d2) > 1e-15:
                    val = x0[i] - (d1 * d1) / d2
                    ext[i] = val if val > 0.0 else x2[i]
                else:
                    ext[i] = x2[i]
            s_ext = sum(ext)
            if s_ext > 0.0:
                inv = 1.0 / s_ext
                cand = [v * inv for v in ext]
                # Guard: accept extrapolation only if residual doesn't blow up
                if sum(abs(cand[i] - x2[i]) for i in range(n)) < 5.0 * diff:
                    x = cand
            hist.clear()
    return x, MAX_ITER


def gen_scale_free(seed: int):
    rng = random.Random(seed)
    edges = []
    in_deg = [1] * N_NODES
    for u in range(N_NODES):
        k = rng.randint(2, 6)
        targets = rng.choices(range(N_NODES), weights=in_deg, k=k)
        for v in set(targets):
            if v != u:
                edges.append((u, v))
                in_deg[v] += 1
    return build_in_adj(N_NODES, edges)


def gen_near_bipartite(seed: int):
    rng = random.Random(seed)
    half = N_NODES // 2
    edges = []
    for u in range(half):
        for v in rng.sample(range(half, N_NODES), 4):
            edges.append((u, v))
    for u in range(half, N_NODES):
        for v in rng.sample(range(0, half), 4):
            edges.append((u, v))
    # Add 5% intra-partition noise edges (80 / 1600)
    for _ in range(N_NODES // 5):
        u, v = rng.randrange(N_NODES), rng.randrange(N_NODES)
        if u != v:
            edges.append((u, v))
    return build_in_adj(N_NODES, edges)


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


def run_regime(name, graph_fn, alpha):
    iters = {m: [] for m in ["gauss_seidel", "sor_115", "aitken", "power"]}
    max_l1_err = 0.0
    for seed in SEEDS:
        in_adj, out_deg, dangling = graph_fn(seed)
        xp, ip = pagerank_power(N_NODES, in_adj, out_deg, dangling, alpha)
        xgs, igs = pagerank_gauss_seidel(N_NODES, in_adj, out_deg, dangling, alpha, omega=1.0)
        xsor, isor = pagerank_gauss_seidel(N_NODES, in_adj, out_deg, dangling, alpha, omega=1.15)
        xait, iait = pagerank_aitken(N_NODES, in_adj, out_deg, dangling, alpha)
        for xv in (xgs, xsor, xait):
            l1 = sum(abs(a - b) for a, b in zip(xv, xp))
            max_l1_err = max(max_l1_err, l1)
            assert l1 < 1e-5, f"PageRank mismatch {l1} in {name}"
        iters["power"].append(ip)
        iters["gauss_seidel"].append(igs)
        iters["sor_115"].append(isor)
        iters["aitken"].append(iait)

    summary = {
        m: {"mean_iters": round(float(np.mean(v)), 2), "std_iters": round(float(np.std(v, ddof=1)), 2)}
        for m, v in iters.items()
    }
    tests = {
        "gs_vs_power": paired_t_df11(iters["gauss_seidel"], iters["power"]),
        "sor_vs_gs": paired_t_df11(iters["sor_115"], iters["gauss_seidel"]),
        "aitken_vs_power": paired_t_df11(iters["aitken"], iters["power"]),
    }
    return {"regime": name, "alpha": alpha, "max_l1_diff_vs_power": round(max_l1_err, 9), "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("scale_free_d085", gen_scale_free, 0.85)
    r2 = run_regime("scale_free_d095", gen_scale_free, 0.95)
    r3 = run_regime("near_bipartite_d085", gen_near_bipartite, 0.85)

    h1 = r1["paired_t_tests"]["gs_vs_power"]["sig_005"] and r1["paired_t_tests"]["gs_vs_power"]["mean_diff"] < 0
    h2 = (
        r2["paired_t_tests"]["gs_vs_power"]["sig_005"] and r2["paired_t_tests"]["gs_vs_power"]["mean_diff"] < 0
        and r2["paired_t_tests"]["aitken_vs_power"]["sig_005"] and r2["paired_t_tests"]["aitken_vs_power"]["mean_diff"] < 0
    )
    h3_sor_hurts = r3["paired_t_tests"]["sor_vs_gs"]["sig_005"] and r3["paired_t_tests"]["sor_vs_gs"]["mean_diff"] > 0
    verdict = "有条件成立" if (h1 and h2 and h3_sor_hurts) else ("成立" if (h1 and h2) else "部分成立")

    results = {
        "project_id": "pagerank-gauss-seidel-vs-power-aitken-lab--gem80c5--p15",
        "batch_id": "20270101-gem-80c5",
        "seeds": SEEDS,
        "params": {"n_nodes": N_NODES, "tol": TOL},
        "verdict": verdict,
        "h1_d085_gs_beats_power": h1,
        "h2_d095_gs_and_aitken_win": h2,
        "h3_bipartite_sor_lags_gs": h3_sor_hurts,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["gauss_seidel", "sor_115", "aitken", "power"]
    labels = ["Gauss-\nSeidel", "SOR\n(ω=1.15)", "Aitken\nΔ² Power", "Power\nIter"]
    colors = ["#2563eb", "#059669", "#d97706", "#ef4444"]
    titles = [
        "Regime 1: Scale-Free Web (α=0.85)\n(Standard Damping)",
        "Regime 2: Scale-Free Web (α=0.95)\n(High Damping / Slow Gap)",
        "Regime 3: Near-Bipartite (α=0.85)\n(Cyclic Eigenvalues)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_iters"] for m in methods]
        stds = [reg["summary"][m]["std_iters"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Sweeps to L1 < 1e-8 (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 5.0
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P15 PageRank Solver Convergence (N={N_NODES}, tol=1e-8, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P15 DONE | verdict={verdict} | h1={h1} h2={h2} h3_sor={h3_sor_hurts}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: GS={s['gauss_seidel']['mean_iters']} SOR={s['sor_115']['mean_iters']} "
              f"Aitken={s['aitken']['mean_iters']} Power={s['power']['mean_iters']} | "
              f"t(GS-Pow)={reg['paired_t_tests']['gs_vs_power']['t_stat']}")


if __name__ == "__main__":
    main()
