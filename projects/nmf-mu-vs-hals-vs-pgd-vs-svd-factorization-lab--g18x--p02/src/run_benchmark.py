"""Single-threaded V1 Benchmark for NMF Solvers (MU vs HALS vs PGD vs SVD)."""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from nmf_solvers import nmf_hals, nmf_mu, nmf_pgd, truncated_svd_baseline


def make_regime(name: str, seed: int, m: int = 120, n: int = 100, r: int = 8) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if name == "sparse_parts":
        W = rng.exponential(1.0, size=(m, r)) * (rng.random((m, r)) < 0.25)
        H = rng.exponential(1.0, size=(r, n)) * (rng.random((r, n)) < 0.35)
        return W @ H + 0.02 * rng.exponential(1.0, size=(m, n))
    if name == "dense_noisy":
        W = rng.uniform(0.0, 1.0, size=(m, r))
        H = rng.uniform(0.0, 1.0, size=(r, n))
        return W @ H + 0.15 * rng.uniform(0.0, 1.0, size=(m, n))
    if name == "ill_conditioned":
        scales = np.geomspace(1.0, 1e-2, r)
        W = rng.exponential(1.0, size=(m, r)) * scales[None, :]
        H = rng.exponential(1.0, size=(r, n))
        return W @ H + 0.01 * rng.exponential(1.0, size=(m, n))
    raise ValueError(name)


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["sparse_parts", "dense_noisy", "ill_conditioned"]
    seeds = list(range(8))
    rank = 8
    max_iter = 120

    results = {}
    for reg in regimes:
        per_alg = {k: {"err": [], "sp": [], "ms": []} for k in ["MU", "HALS", "PGD", "SVD (Unconstrained)"]}
        for s in seeds:
            X = make_regime(reg, 100 + s)
            for name, fn in [
                ("MU", lambda: nmf_mu(X, rank, max_iter, seed=s)),
                ("HALS", lambda: nmf_hals(X, rank, max_iter, seed=s)),
                ("PGD", lambda: nmf_pgd(X, rank, max_iter, seed=s)),
                ("SVD (Unconstrained)", lambda: truncated_svd_baseline(X, rank)),
            ]:
                r = fn()
                per_alg[name]["err"].append(r["rel_err"])
                per_alg[name]["sp"].append(r["sparsity_w"])
                per_alg[name]["ms"].append(r["runtime_ms"])
        results[reg] = {
            alg: {
                "rel_err_median": float(np.median(v["err"])),
                "rel_err_p25": float(np.percentile(v["err"], 25)),
                "rel_err_p75": float(np.percentile(v["err"], 75)),
                "sparsity_median": float(np.median(v["sp"])),
                "runtime_median_ms": float(np.median(v["ms"])),
            }
            for alg, v in per_alg.items()
        }

    (out_dir / "nmf_metrics.json").write_text(json.dumps({"rank": rank, "max_iter": max_iter, "seeds": len(seeds), "regimes": results}, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    algs = ["MU", "HALS", "PGD", "SVD (Unconstrained)"]
    colors = {"MU": "#d62728", "HALS": "#2ca02c", "PGD": "#1f77b4", "SVD (Unconstrained)": "#7f7f7f"}
    markers = {"MU": "s", "HALS": "D", "PGD": "o", "SVD (Unconstrained)": "^"}
    reg_labels = ["Sparse Parts", "Dense Noisy", "Ill-Conditioned"]
    xs = np.arange(len(regimes))
    offs = np.linspace(-0.22, 0.22, len(algs))

    # Panel A: Relative Reconstruction Error
    ax = axes[0]
    for ai, alg in enumerate(algs):
        meds = [results[r][alg]["rel_err_median"] for r in regimes]
        lo = [results[r][alg]["rel_err_median"] - results[r][alg]["rel_err_p25"] for r in regimes]
        hi = [results[r][alg]["rel_err_p75"] - results[r][alg]["rel_err_median"] for r in regimes]
        ax.errorbar(xs + offs[ai], meds, yerr=[lo, hi], fmt=markers[alg], color=colors[alg], capsize=4, markersize=7, label=alg)
    ax.set_xticks(xs)
    ax.set_xticklabels(reg_labels)
    ax.set_ylabel("Relative Frobenius Error (lower better)")
    ax.set_title("A. Reconstruction Error (Median & IQR)")
    ax.grid(True, alpha=0.25)

    # Panel B: Hoyer Sparsity of W
    ax = axes[1]
    for ai, alg in enumerate(algs):
        vals = [results[r][alg]["sparsity_median"] for r in regimes]
        ax.scatter(xs + offs[ai], vals, color=colors[alg], marker=markers[alg], s=75, label=alg)
    ax.set_xticks(xs)
    ax.set_xticklabels(reg_labels)
    ax.set_ylabel("Hoyer Sparsity of Basis W (higher = more part-based)")
    ax.set_ylim(0.0, 1.0)
    ax.set_title("B. Part-Based Basis Sparsity (Hoyer)")
    ax.grid(True, alpha=0.25)

    # Panel C: Runtime
    ax = axes[2]
    for ai, alg in enumerate(algs):
        vals = [results[r][alg]["runtime_median_ms"] for r in regimes]
        ax.scatter(xs + offs[ai], vals, color=colors[alg], marker=markers[alg], s=75, label=alg)
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xticklabels(reg_labels)
    ax.set_ylabel("Single-Thread Runtime (ms, log)")
    ax.set_title("C. Solver Runtime (120 Iters, 120x100, r=8)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=9)
    fig.suptitle("Batch 18 P02 — NMF Solvers (MU vs HALS vs PGD vs Truncated SVD, 8 seeds)", fontweight="bold")
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "nmf_benchmark.png")
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    main()
