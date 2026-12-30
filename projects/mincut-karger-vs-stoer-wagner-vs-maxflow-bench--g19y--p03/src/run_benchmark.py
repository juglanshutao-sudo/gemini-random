"""Run P03 Global Minimum Cut benchmark (single-threaded)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns = [16, 24, 36, 48, 64]
    seeds = 5
    algos = ["Stoer-Wagner", "Repeated MaxFlow (SciPy)", "Karger (10 trials)", "Karger-Stein (2 trials)"]

    scaling = {}
    for regime, dense in [("sparse_bridge", False), ("dense_bridge", True)]:
        meds = {a: [] for a in algos}
        for n in ns:
            ts = {a: [] for a in algos}
            for s in range(seeds):
                rng = np.random.default_rng(1903 + n * 17 + s)
                W, true_cut = make_planted_bridge_graph(n, rng, dense=dense)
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
            for a in algos:
                meds[a].append(float(np.median(ts[a])))
        scaling[regime] = {
            "med_ms": meds,
            "power_law": {a: power_law_fit(ns, meds[a]) for a in algos},
        }

    # Reliability vs trial budget on N=32 sparse planted bridge (30 replicates)
    trials_list = [1, 2, 5, 10, 20]
    reps = 30
    reliability = {"Karger": [], "Karger-Stein": []}
    for tr in trials_list:
        k_hits, ks_hits = 0, 0
        for r in range(reps):
            rng_g = np.random.default_rng(9000 + r)
            W, true_cut = make_planted_bridge_graph(32, rng_g, dense=False)
            if abs(karger_mincut(W, tr, np.random.default_rng(10000 + r * 31 + tr)) - true_cut) < 1e-6:
                k_hits += 1
            if abs(karger_stein_mincut(W, tr, np.random.default_rng(20000 + r * 31 + tr)) - true_cut) < 1e-6:
                ks_hits += 1
        reliability["Karger"].append(k_hits / reps)
        reliability["Karger-Stein"].append(ks_hits / reps)

    payload = {"ns": ns, "seeds": seeds, "scaling": scaling, "trials_list": trials_list, "reliability_n32": reliability}
    (out_dir / "mincut_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=160)
    colors = {
        "Stoer-Wagner": "#1f77b4",
        "Repeated MaxFlow (SciPy)": "#111111",
        "Karger (10 trials)": "#ff7f0e",
        "Karger-Stein (2 trials)": "#2ca02c",
    }
    markers = {"Stoer-Wagner": "o", "Repeated MaxFlow (SciPy)": "s", "Karger (10 trials)": "^", "Karger-Stein (2 trials)": "D"}

    for ax, (regime, title) in zip(axes[:2], [("sparse_bridge", "A. Sparse Planted-Bridge Scaling"), ("dense_bridge", "B. Dense Planted-Bridge Scaling")]):
        for a in algos:
            pl = scaling[regime]["power_law"][a]
            ax.loglog(ns, scaling[regime]["med_ms"][a], marker=markers[a], color=colors[a], lw=1.9, ms=5.5,
                      label=f"{a} (α={pl['slope']:.2f}±{pl['ci95']:.2f})")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Vertices N")
        ax.set_ylabel("Median Runtime (ms)")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(loc="upper left", fontsize=7.6, frameon=True)

    ax = axes[2]
    ax.plot(trials_list, reliability["Karger"], marker="^", color="#ff7f0e", lw=2.0, ms=6, label="Karger (Flat Contraction)")
    ax.plot(trials_list, reliability["Karger-Stein"], marker="D", color="#2ca02c", lw=2.0, ms=6, label="Karger-Stein (Recursive)")
    ax.axhline(1.0, ls="--", color="#1f77b4", lw=1.3, label="Exact (Stoer-Wagner / MaxFlow)")
    ax.set_ylim(0.0, 1.08)
    ax.set_title("C. Exact Min-Cut Recovery Rate (N=32, 30 reps)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Number of Trials T")
    ax.set_ylabel("Exact Cut Recovery Probability")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="lower right", fontsize=8.2, frameon=True)

    fig.suptitle("Global Minimum Cut: Stoer-Wagner vs Karger vs Karger-Stein vs Max-Flow (Batch g19y P03)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.02, 1.0, 0.94])
    fig.savefig(out_dir / "mincut_benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 benchmark complete.")


if __name__ == "__main__":
    main()
