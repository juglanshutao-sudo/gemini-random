"""Run P03 Bipartite Matching Benchmark (6 sizes df=4, Hopcroft-Karp vs Kuhn vs Hungarian)."""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from matching_algos import hopcroft_karp_matching, kuhn_matching, hungarian_min_cost, verify_matching


def gen_sparse_random(n: int, seed: int, deg: int = 5):
    rng = random.Random(seed)
    adj = []
    for u in range(n):
        nbrs = set()
        while len(nbrs) < min(deg, n):
            nbrs.add(rng.randrange(n))
        adj.append(sorted(nbrs))
    return adj


def gen_adversarial_chain(n: int, seed: int):
    """Bipartite graph with long augmenting chains and sparse cross-links (stresses Kuhn vs Hopcroft-Karp)."""
    rng = random.Random(seed)
    adj = [[] for _ in range(n)]
    for i in range(n):
        adj[i].append(i)
        if i + 1 < n:
            adj[i].append(i + 1)
        if i + 2 < n and rng.random() < 0.35:
            adj[i].append(i + 2)
    # Shuffle left vertex ordering so greedy matching gets trapped in suboptimal pairings
    perm = list(range(n))
    rng.shuffle(perm)
    return [adj[p] for p in perm]


def gen_dense_cost(n: int, seed: int):
    rng = random.Random(seed)
    return [[rng.uniform(1.0, 100.0) for _ in range(n)] for _ in range(n)]


def fit_slope_se(xs, ys):
    lx = np.log(np.asarray(xs, dtype=float))
    ly = np.log(np.asarray(ys, dtype=float))
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = float(np.sum((ly - pred) ** 2))
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2))
    df = max(1, len(lx) - 2)
    se = float(np.sqrt(ss_res / (df * np.sum((lx - np.mean(lx)) ** 2))))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
    return round(float(slope), 4), round(se, 4), round(r2, 4), df


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    sizes_unw = [100, 200, 400, 800, 1200, 1600]
    sizes_hung = [40, 80, 120, 160, 200, 240]
    seeds = [11, 22, 33, 44, 55]

    # Warm-up
    w_adj = gen_sparse_random(100, 1)
    hopcroft_karp_matching(100, 100, w_adj)
    kuhn_matching(100, 100, w_adj)
    hungarian_min_cost(gen_dense_cost(40, 1))

    summary = {
        "metadata": {"seeds": seeds, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"), "timed_scope": "solve_only"},
        "unweighted": {},
        "weighted_hungarian": {"series": [], "slope": {}},
    }

    for tkey, tlabel, gen_fn in [
        ("sparse_random", "Sparse Random Bipartite (d=5)", gen_sparse_random),
        ("adversarial_chain", "Adversarial Augmenting Chain", gen_adversarial_chain),
    ]:
        data = {"Hopcroft-Karp": [], "Kuhn (Iter)": []}
        for n in sizes_unw:
            times_hk, times_ku = [], []
            for s in seeds:
                adj = gen_fn(n, s)
                order = ["Hopcroft-Karp", "Kuhn (Iter)"]
                random.Random(s + n).shuffle(order)
                res_m = {}
                for alg in order:
                    t0 = time.perf_counter()
                    if alg == "Hopcroft-Karp":
                        m_cnt, pu = hopcroft_karp_matching(n, n, adj)
                    else:
                        m_cnt, pu = kuhn_matching(n, n, adj)
                    dt = (time.perf_counter() - t0) * 1000.0
                    assert verify_matching(n, n, adj, pu) == m_cnt
                    res_m[alg] = m_cnt
                    (times_hk if alg == "Hopcroft-Karp" else times_ku).append(dt)
                assert res_m["Hopcroft-Karp"] == res_m["Kuhn (Iter)"], "Cardinality mismatch!"
            for alg, arr_l in [("Hopcroft-Karp", times_hk), ("Kuhn (Iter)", times_ku)]:
                arr = np.array(arr_l)
                data[alg].append({
                    "n": n,
                    "ms_median": round(float(np.median(arr)), 4),
                    "ms_p25": round(float(np.percentile(arr, 25)), 4),
                    "ms_p75": round(float(np.percentile(arr, 75)), 4),
                })
        slopes = {}
        for alg in ("Hopcroft-Karp", "Kuhn (Iter)"):
            sl, se, r2, df = fit_slope_se([r["n"] for r in data[alg]], [r["ms_median"] for r in data[alg]])
            slopes[alg] = {"alpha": sl, "se": se, "r2": r2, "df": df}
        summary["unweighted"][tkey] = {"series": data, "slopes": slopes}

    # Weighted Hungarian O(n^3) scaling
    for n in sizes_hung:
        ts = []
        for s in seeds:
            cost = gen_dense_cost(n, s)
            t0 = time.perf_counter()
            tot, assign = hungarian_min_cost(cost)
            ts.append((time.perf_counter() - t0) * 1000.0)
            assert len(set(assign)) == n and tot > 0.0
        arr = np.array(ts)
        summary["weighted_hungarian"]["series"].append({
            "n": n,
            "ms_median": round(float(np.median(arr)), 4),
            "ms_p25": round(float(np.percentile(arr, 25)), 4),
            "ms_p75": round(float(np.percentile(arr, 75)), 4),
        })
    sl, se, r2, df = fit_slope_se(
        [r["n"] for r in summary["weighted_hungarian"]["series"]],
        [r["ms_median"] for r in summary["weighted_hungarian"]["series"]],
    )
    summary["weighted_hungarian"]["slope"] = {"alpha": sl, "se": se, "r2": r2, "df": df}

    (out_dir / "matching_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.9), dpi=160)
    colors = {"Hopcroft-Karp": "#1f7a5c", "Kuhn (Iter)": "#c0392b", "Hungarian O(n^3)": "#2980b9"}

    for ax, (tkey, title) in zip(axes[:2], [
        ("sparse_random", "A. Sparse Random Bipartite (d=5)"),
        ("adversarial_chain", "B. Adversarial Augmenting Chain"),
    ]):
        td = summary["unweighted"][tkey]
        for alg, mk, ls in [("Hopcroft-Karp", "o", "-"), ("Kuhn (Iter)", "s", "--")]:
            rows = td["series"][alg]
            xs = [r["n"] for r in rows]
            med = [r["ms_median"] for r in rows]
            p25 = [r["ms_p25"] for r in rows]
            p75 = [r["ms_p75"] for r in rows]
            sl = td["slopes"][alg]
            ax.plot(xs, med, marker=mk, linestyle=ls, color=colors[alg], lw=2.1, ms=6.0,
                    label=f"{alg} (α={sl['alpha']:.2f}±{sl['se']:.2f})")
            ax.fill_between(xs, p25, p75, color=colors[alg], alpha=0.14)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Side Size $n$ (log)")
        ax.set_ylabel("Solve Time (ms, log; Median & IQR)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8.2, loc="upper left")

    h_rows = summary["weighted_hungarian"]["series"]
    hsl = summary["weighted_hungarian"]["slope"]
    axes[2].plot([r["n"] for r in h_rows], [r["ms_median"] for r in h_rows], marker="D", color=colors["Hungarian O(n^3)"],
                 lw=2.1, ms=6.0, label=f"Hungarian (α={hsl['alpha']:.2f}±{hsl['se']:.2f})")
    axes[2].fill_between([r["n"] for r in h_rows], [r["ms_p25"] for r in h_rows], [r["ms_p75"] for r in h_rows],
                         color=colors["Hungarian O(n^3)"], alpha=0.14)
    axes[2].set_xscale("log"); axes[2].set_yscale("log")
    axes[2].set_title("C. Dense Weighted Assignment (Hungarian)", fontsize=11, fontweight="bold")
    axes[2].set_xlabel("Matrix Size $n \\times n$ (log)")
    axes[2].set_ylabel("Solve Time (ms, log; Median & IQR)")
    axes[2].grid(True, which="both", alpha=0.25)
    axes[2].legend(fontsize=8.2, loc="upper left")

    fig.suptitle("Bipartite Matching & Assignment Scaling (df=4, Shaded Bands = IQR)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "matching_benchmark.png")
    plt.close(fig)
    print("P03 bipartite matching benchmark complete.")


if __name__ == "__main__":
    main()
