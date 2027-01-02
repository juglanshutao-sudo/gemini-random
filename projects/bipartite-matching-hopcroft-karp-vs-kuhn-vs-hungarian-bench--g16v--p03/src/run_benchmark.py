"""V2 Benchmark for Bipartite Matching: True Adversarial Augmenting Chain (no greedy shortcut) + SciPy Hungarian Parity."""
from __future__ import annotations
import json
import math
import random
import time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from matching_algos import hopcroft_karp_matching, kuhn_matching, hungarian_min_cost


def gen_sparse_random(n: int, avg_deg: int, seed: int):
    rng = random.Random(seed)
    adj = []
    for _ in range(n):
        deg = max(1, min(n, avg_deg))
        adj.append(rng.sample(range(n), deg))
    return adj


def gen_adversarial_chain(n: int, seed: int):
    """Constructs a worst-case layered chain where naive DFS order causes long augmenting paths."""
    rng = random.Random(seed)
    # Reverse-ordered shifted edges force sequential DFS to cascade across the chain
    adj = [[] for _ in range(n)]
    for i in range(n):
        # Put the conflicting neighbor first (i-1), then the unique neighbor (i)
        if i > 0:
            adj[i].append(i - 1)
        adj[i].append(i)
        if i + 2 < n and rng.random() < 0.25:
            adj[i].append(i + 2)
    return adj


def fit_power_law(ns, ys):
    lx = np.log(np.array(ns, dtype=np.float64))
    ly = np.log(np.maximum(1e-9, np.array(ys, dtype=np.float64)))
    slope, intercept = np.polyfit(lx, ly, 1)
    resid = ly - (slope * lx + intercept)
    ss_tot = float(np.sum((ly - np.mean(ly)) ** 2)) + 1e-12
    r2 = 1.0 - float(np.sum(resid ** 2)) / ss_tot
    se = float(np.sqrt(np.sum(resid ** 2) / max(1, len(ns) - 2) / np.sum((lx - lx.mean()) ** 2)))
    return float(slope), se, r2


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    unweighted_ns = [100, 200, 400, 800, 1200]
    weighted_ns = [40, 80, 120, 160, 200, 240]
    seeds = [11, 22, 33, 44, 55, 66, 77, 88]

    metrics = {
        "metadata": {
            "unweighted_ns": unweighted_ns,
            "weighted_ns": weighted_ns,
            "seeds": seeds,
            "n_seeds": len(seeds),
            "greedy_init": False,
            "slope_uncertainty": "1 SE (OLS log-log)",
        },
        "sparse_random": {"Hopcroft-Karp": [], "Kuhn (Iter)": []},
        "adversarial_chain": {"Hopcroft-Karp": [], "Kuhn (Iter)": []},
        "weighted_hungarian": {"Hungarian (Python)": [], "SciPy LSA (C++)": []},
        "scaling": {},
    }

    for regime_name, gen_fn in [
        ("sparse_random", lambda n, s: gen_sparse_random(n, 4, s)),
        ("adversarial_chain", lambda n, s: gen_adversarial_chain(n, s)),
    ]:
        for n in unweighted_ns:
            hk_ms, ku_ms, hk_phases, aug_cnts = [], [], [], []
            for s in seeds:
                adj = gen_fn(n, s)
                t0 = time.perf_counter()
                m1, _, st1 = hopcroft_karp_matching(n, n, adj, use_greedy_init=False)
                hk_ms.append((time.perf_counter() - t0) * 1000.0)
                hk_phases.append(st1["phases"])
                aug_cnts.append(st1["aug_paths"])
                t0 = time.perf_counter()
                m2, _, _ = kuhn_matching(n, n, adj, use_greedy_init=False)
                ku_ms.append((time.perf_counter() - t0) * 1000.0)
                assert m1 == m2, f"Mismatch {m1} != {m2}"
            metrics[regime_name]["Hopcroft-Karp"].append({
                "n": n, "median_ms": round(float(np.median(hk_ms)), 4),
                "p25_ms": round(float(np.percentile(hk_ms, 25)), 4),
                "p75_ms": round(float(np.percentile(hk_ms, 75)), 4),
                "median_phases": round(float(np.median(hk_phases)), 2),
                "median_aug_paths": round(float(np.median(aug_cnts)), 1),
            })
            metrics[regime_name]["Kuhn (Iter)"].append({
                "n": n, "median_ms": round(float(np.median(ku_ms)), 4),
                "p25_ms": round(float(np.percentile(ku_ms, 25)), 4),
                "p75_ms": round(float(np.percentile(ku_ms, 75)), 4),
            })

    for n in weighted_ns:
        py_ms, sp_ms = [], []
        for s in seeds:
            rng = np.random.default_rng(s + n)
            mat = rng.uniform(1.0, 100.0, size=(n, n))
            mat_list = mat.tolist()
            t0 = time.perf_counter()
            tot, assign = hungarian_min_cost(mat_list)
            py_ms.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter()
            r_ind, c_ind = linear_sum_assignment(mat)
            sp_ms.append((time.perf_counter() - t0) * 1000.0)
            sp_tot = float(mat[r_ind, c_ind].sum())
            assert math.isclose(tot, sp_tot, rel_tol=1e-9, abs_tol=1e-7), f"Hungarian vs SciPy mismatch: {tot} vs {sp_tot}"
            assert math.isclose(tot, sum(mat_list[i][assign[i]] for i in range(n)), rel_tol=1e-9)
        metrics["weighted_hungarian"]["Hungarian (Python)"].append({
            "n": n, "median_ms": round(float(np.median(py_ms)), 4),
            "p25_ms": round(float(np.percentile(py_ms, 25)), 4),
            "p75_ms": round(float(np.percentile(py_ms, 75)), 4),
        })
        metrics["weighted_hungarian"]["SciPy LSA (C++)"].append({
            "n": n, "median_ms": round(float(np.median(sp_ms)), 4),
            "p25_ms": round(float(np.percentile(sp_ms, 25)), 4),
            "p75_ms": round(float(np.percentile(sp_ms, 75)), 4),
        })

    for key, algos in [
        ("sparse_random", ["Hopcroft-Karp", "Kuhn (Iter)"]),
        ("adversarial_chain", ["Hopcroft-Karp", "Kuhn (Iter)"]),
    ]:
        metrics["scaling"][key] = {}
        for a in algos:
            rows = metrics[key][a]
            slope, se, r2 = fit_power_law([r["n"] for r in rows], [r["median_ms"] for r in rows])
            metrics["scaling"][key][a] = {"alpha": round(slope, 4), "se": round(se, 4), "r2": round(r2, 4)}

    for a in ["Hungarian (Python)", "SciPy LSA (C++)"]:
        rows = metrics["weighted_hungarian"][a]
        slope, se, r2 = fit_power_law([r["n"] for r in rows], [r["median_ms"] for r in rows])
        metrics["scaling"][a] = {"alpha": round(slope, 4), "se": round(se, 4), "r2": round(r2, 4)}

    (out_dir / "matching_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.0), dpi=160)

    # Panel A & B: Unweighted
    for ax, key, title in [
        (axes[0], "sparse_random", "A. Sparse Random (deg=4, Pure Search)"),
        (axes[1], "adversarial_chain", "B. Adversarial Chain (No Greedy Shortcut)"),
    ]:
        for algo, col, mk in [("Hopcroft-Karp", "#059669", "o"), ("Kuhn (Iter)", "#dc2626", "s")]:
            rows = metrics[key][algo]
            ns = [r["n"] for r in rows]
            med = [r["median_ms"] for r in rows]
            p25 = [r["p25_ms"] for r in rows]
            p75 = [r["p75_ms"] for r in rows]
            sc = metrics["scaling"][key][algo]
            lbl = f"{algo} (α={sc['alpha']:.2f}±{sc['se']:.2f} SE, R²={sc['r2']:.3f})"
            ax.plot(ns, med, marker=mk, color=col, lw=2.0, label=lbl)
            ax.fill_between(ns, p25, p75, color=col, alpha=0.16)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(unweighted_ns)
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_title(title)
        ax.set_xlabel("Vertices per Side n")
        ax.set_ylabel("Runtime (ms, log, Median & IQR)")
        ax.legend(fontsize=7.6, loc="upper left")

    # Panel C: Weighted Assignment (Python Hungarian vs SciPy C++ LSA)
    ax = axes[2]
    for algo, col, mk in [("Hungarian (Python)", "#2563eb", "^"), ("SciPy LSA (C++)", "#7c3aed", "D")]:
        rows = metrics["weighted_hungarian"][algo]
        ns = [r["n"] for r in rows]
        med = [r["median_ms"] for r in rows]
        p25 = [r["p25_ms"] for r in rows]
        p75 = [r["p75_ms"] for r in rows]
        sc = metrics["scaling"][algo]
        lbl = f"{algo} (α={sc['alpha']:.2f}±{sc['se']:.2f} SE)"
        ax.plot(ns, med, marker=mk, color=col, lw=2.0, label=lbl)
        ax.fill_between(ns, p25, p75, color=col, alpha=0.16)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(weighted_ns)
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_title("C. Dense Weighted Assignment (n×n, Exact Parity)")
    ax.set_xlabel("Matrix Dimension n")
    ax.set_ylabel("Runtime (ms, log, Median & IQR)")
    ax.legend(fontsize=7.6, loc="upper left")

    fig.suptitle(f"Bipartite Matching & Assignment (V2, {len(seeds)} seeds, Pure Augmenting-Path Search)", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "matching_benchmark.png")
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    main()
