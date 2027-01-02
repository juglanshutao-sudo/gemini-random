"""Run P03 Global Minimum Cut benchmark (V2 — O(V^2) contraction, pure Karger-Stein, Wilson CI, clean shared legend)."""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
import numpy as np
from scipy import stats

from mincut_algos import (
    karger_mincut,
    karger_stein_mincut,
    make_planted_bridge_graph,
    repeated_maxflow_mincut,
    stoer_wagner,
)


def power_law_fit(ns: list[int], times: list[float]) -> dict:
    x = np.log(np.asarray(ns, dtype=np.float64))
    y = np.log(np.asarray(times, dtype=np.float64))
    res = stats.linregress(x, y)
    t_crit = float(stats.t.ppf(0.975, df=len(ns) - 2))
    return {
        "slope": round(float(res.slope), 3),
        "ci95": round(t_crit * float(res.stderr), 3),
        "r2": round(float(res.rvalue ** 2), 4),
    }


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [16, 24, 36, 48, 64]
    seeds = 5
    algos = ["Stoer-Wagner", "Repeated MaxFlow (SciPy)", "Karger (10 trials)", "Karger-Stein (2 trials)"]

    scaling = {}
    for regime, dense in [("sparse_bridge", False), ("dense_bridge", True)]:
        meds, p25s, p75s = ({a: [] for a in algos} for _ in range(3))
        densities = []
        for n in ns:
            ts = {a: [] for a in algos}
            dens_n = []
            for s in range(seeds):
                rng = np.random.default_rng(1903 + n * 17 + s)
                W, true_cut = make_planted_bridge_graph(n, rng, dense=dense)
                dens_n.append(float(np.count_nonzero(W) / (n * (n - 1))))
                for a in algos:
                    t0 = time.perf_counter()
                    if a == "Stoer-Wagner":
                        val = stoer_wagner(W)
                        assert abs(val - true_cut) < 1e-6
                    elif a == "Repeated MaxFlow (SciPy)":
                        val = repeated_maxflow_mincut(W)
                        assert abs(val - true_cut) < 1e-6
                    elif a == "Karger (10 trials)":
                        karger_mincut(W, 10, np.random.default_rng(500 + s))
                    else:
                        karger_stein_mincut(W, 2, np.random.default_rng(700 + s))
                    ts[a].append((time.perf_counter() - t0) * 1000.0)
            densities.append(round(float(np.mean(dens_n)), 3))
            for a in algos:
                meds[a].append(float(np.median(ts[a])))
                p25s[a].append(float(np.percentile(ts[a], 25)))
                p75s[a].append(float(np.percentile(ts[a], 75)))
        scaling[regime] = {
            "edge_density": densities,
            "med_ms": meds,
            "p25_ms": p25s,
            "p75_ms": p75s,
            "power_law": {a: power_law_fit(ns, meds[a]) for a in algos},
        }

    # Reliability on harder near-balanced bridge graph (N=28, 40 reps) with Wilson 95% CI
    trials_list = [1, 2, 5, 10, 20]
    reps = 40
    reliability = {"Karger": [], "Karger_ci": [], "Karger-Stein": [], "Karger-Stein_ci": []}
    for tr in trials_list:
        k_hits, ks_hits = 0, 0
        for r in range(reps):
            rng_g = np.random.default_rng(9000 + r)
            W, true_cut = make_planted_bridge_graph(28, rng_g, dense=False, hard_bridge=True)
            if abs(karger_mincut(W, tr, np.random.default_rng(10000 + r * 31 + tr)) - true_cut) < 1e-6:
                k_hits += 1
            if abs(karger_stein_mincut(W, tr, np.random.default_rng(20000 + r * 31 + tr)) - true_cut) < 1e-6:
                ks_hits += 1
        reliability["Karger"].append(k_hits / reps)
        reliability["Karger_ci"].append(list(wilson_ci(k_hits, reps)))
        reliability["Karger-Stein"].append(ks_hits / reps)
        reliability["Karger-Stein_ci"].append(list(wilson_ci(ks_hits, reps)))

    payload = {"ns": ns, "seeds": seeds, "scaling": scaling, "trials_list": trials_list, "reps": reps, "reliability_hard_n28": reliability}
    (out_dir / "mincut_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 3-panel V2 plot (shared bottom legend, explicit ticks, Wilson 95% CI)
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.1), dpi=160)
    colors = {
        "Stoer-Wagner": "#1f77b4",
        "Repeated MaxFlow (SciPy)": "#111111",
        "Karger (10 trials)": "#ff7f0e",
        "Karger-Stein (2 trials)": "#2ca02c",
    }
    markers = {"Stoer-Wagner": "o", "Repeated MaxFlow (SciPy)": "s", "Karger (10 trials)": "^", "Karger-Stein (2 trials)": "D"}

    for ax, (regime, title) in zip(axes[:2], [("sparse_bridge", "A. Sparse Bridge Scaling (IQR)"), ("dense_bridge", "B. Dense Bridge Scaling (IQR)")]):
        for a in algos:
            pl = scaling[regime]["power_law"][a]
            ax.loglog(ns, scaling[regime]["med_ms"][a], marker=markers[a], color=colors[a], lw=1.9, ms=5.5,
                      label=f"{a} (α={pl['slope']:.2f}±{pl['ci95']:.2f})")
            ax.fill_between(ns, scaling[regime]["p25_ms"][a], scaling[regime]["p75_ms"][a], color=colors[a], alpha=0.12)
        ax.set_xticks(ns)
        ax.set_xticklabels([str(n) for n in ns])
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Vertices N")
        ax.set_ylabel("Median Runtime (ms)")
        ax.grid(True, which="both", alpha=0.25)

    ax = axes[2]
    for name, col, mk in [("Karger", "#ff7f0e", "^"), ("Karger-Stein", "#2ca02c", "D")]:
        ys = reliability[name]
        cis = reliability[f"{name}_ci"]
        lo = [max(0.0, y - c[0]) for y, c in zip(ys, cis)]
        hi = [max(0.0, c[1] - y) for y, c in zip(ys, cis)]
        ax.errorbar(trials_list, ys, yerr=[lo, hi], marker=mk, color=col, lw=2.0, ms=6, capsize=3, label=f"{name} (95% Wilson CI)")
    ax.axhline(1.0, ls=":", color="#111111", lw=1.3, label="Exact (Stoer-Wagner / MaxFlow)")
    ax.set_ylim(0.0, 1.08)
    ax.set_xticks(trials_list)
    ax.set_title("C. Hard-Bridge Exact Recovery (N=28, 40 reps)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Number of Trials T")
    ax.set_ylabel("Exact Cut Recovery Probability")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="lower right", fontsize=8.0, frameon=True)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8.4, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Global Minimum Cut: Stoer-Wagner vs Karger vs Pure Karger-Stein vs Max-Flow (Batch g19y P03 V2)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.09, 1.0, 0.94])
    fig.savefig(out_dir / "mincut_benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    main()
