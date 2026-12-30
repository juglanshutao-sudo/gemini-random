"""Single-threaded V2 Benchmark for NMF Solvers (Wall-Clock Trace + IQR Bars + NNDSVDa)."""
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
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np

from nmf_solvers import hoyer_sparsity, nmf_hals, nmf_mu, nmf_pgd, truncated_svd_baseline


def make_regime(name: str, seed: int, m: int = 120, n: int = 100, r: int = 8):
    rng = np.random.default_rng(seed)
    if name == "sparse_parts":
        W = rng.exponential(1.0, size=(m, r)) * (rng.random((m, r)) < 0.25)
        H = rng.exponential(1.0, size=(r, n)) * (rng.random((r, n)) < 0.35)
        return W @ H + 0.02 * rng.exponential(1.0, size=(m, n)), hoyer_sparsity(W)
    if name == "dense_noisy":
        W = rng.uniform(0.0, 1.0, size=(m, r))
        H = rng.uniform(0.0, 1.0, size=(r, n))
        return W @ H + 0.15 * rng.uniform(0.0, 1.0, size=(m, n)), hoyer_sparsity(W)
    if name == "ill_conditioned":
        scales = np.geomspace(1.0, 1e-2, r)
        W = rng.exponential(1.0, size=(m, r)) * scales[None, :]
        H = rng.exponential(1.0, size=(r, n))
        return W @ H + 0.01 * rng.exponential(1.0, size=(m, n)), hoyer_sparsity(W)
    raise ValueError(name)


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["sparse_parts", "dense_noisy", "ill_conditioned"]
    seeds = list(range(8))
    rank = 8
    max_iter = 120
    algs = ["MU", "HALS", "NeNMF-PGD", "HALS (NNDSVDa)", "SVD (Unconstrained)"]

    results = {}
    traces_sparse = {}
    true_sparsity = {}

    for reg in regimes:
        per = {k: {"err": [], "sp": [], "ms": [], "traces": []} for k in algs}
        tsps = []
        for s in seeds:
            X, wsp = make_regime(reg, 100 + s)
            tsps.append(wsp)
            jobs = [
                ("MU", lambda: nmf_mu(X, rank, max_iter, seed=s)),
                ("HALS", lambda: nmf_hals(X, rank, max_iter, seed=s)),
                ("NeNMF-PGD", lambda: nmf_pgd(X, rank, max_iter, seed=s)),
                ("HALS (NNDSVDa)", lambda: nmf_hals(X, rank, max_iter, seed=s, init="nndsvda")),
                ("SVD (Unconstrained)", lambda: truncated_svd_baseline(X, rank)),
            ]
            for name, fn in jobs:
                r = fn()
                per[name]["err"].append(r["rel_err"])
                per[name]["sp"].append(r["sparsity_w"])
                per[name]["ms"].append(r["runtime_ms"])
                if "trace" in r:
                    per[name]["traces"].append(r["trace"])
        true_sparsity[reg] = float(np.median(tsps))
        results[reg] = {
            alg: {
                "rel_err_median": float(np.median(v["err"])),
                "rel_err_p25": float(np.percentile(v["err"], 25)),
                "rel_err_p75": float(np.percentile(v["err"], 75)),
                "sparsity_median": float(np.median(v["sp"])),
                "sparsity_p25": float(np.percentile(v["sp"], 25)),
                "sparsity_p75": float(np.percentile(v["sp"], 75)),
                "runtime_median_ms": float(np.median(v["ms"])),
                "runtime_p25_ms": float(np.percentile(v["ms"], 25)),
                "runtime_p75_ms": float(np.percentile(v["ms"], 75)),
            }
            for alg, v in per.items()
        }
        if reg == "ill_conditioned":
            for alg in algs[:-1]:
                arr = np.array(per[alg]["traces"])
                traces_sparse[alg] = {
                    "time_ms": np.median(arr[:, :, 1], axis=0).tolist(),
                    "err_med": np.median(arr[:, :, 2], axis=0).tolist(),
                }

    (out_dir / "nmf_metrics.json").write_text(
        json.dumps({"rank": rank, "max_iter": max_iter, "seeds": len(seeds), "true_w_sparsity": true_sparsity, "regimes": results, "ill_cond_trace": traces_sparse}, indent=2) + "\n",
        encoding="utf-8",
    )

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.0), dpi=150)
    colors = {"MU": "#d62728", "HALS": "#2ca02c", "NeNMF-PGD": "#1f77b4", "HALS (NNDSVDa)": "#0ea5e9", "SVD (Unconstrained)": "#7f7f7f"}
    markers = {"MU": "s", "HALS": "D", "NeNMF-PGD": "o", "HALS (NNDSVDa)": "P", "SVD (Unconstrained)": "^"}
    reg_labels = ["Sparse Parts", "Dense Noisy", "Ill-Conditioned"]
    xs = np.arange(len(regimes))
    offs = np.linspace(-0.28, 0.28, len(algs))

    # Panel A: Error vs Wall-Clock Time on Ill-Conditioned
    ax = axes[0]
    for alg in algs[:-1]:
        d = traces_sparse[alg]
        ax.semilogy(d["time_ms"], d["err_med"], color=colors[alg], marker=markers[alg], markersize=5, linewidth=1.8, label=alg)
    svd_e = results["ill_conditioned"]["SVD (Unconstrained)"]["rel_err_median"]
    ax.axhline(svd_e, color="#7f7f7f", linestyle="--", linewidth=1.2, label="SVD Lower Bound")
    ax.set_xlabel("Wall-Clock Time (ms, median of 8 seeds)")
    ax.set_ylabel("Relative Frobenius Error (log)")
    ax.set_title("A. Ill-Conditioned Convergence vs Time")
    ax.grid(True, which="both", alpha=0.25)

    # Panel B: Hoyer Sparsity with IQR + W_true reference
    ax = axes[1]
    for ai, alg in enumerate(algs):
        meds = [results[r][alg]["sparsity_median"] for r in regimes]
        lo = [results[r][alg]["sparsity_median"] - results[r][alg]["sparsity_p25"] for r in regimes]
        hi = [results[r][alg]["sparsity_p75"] - results[r][alg]["sparsity_median"] for r in regimes]
        ax.errorbar(xs + offs[ai], meds, yerr=[lo, hi], fmt=markers[alg], color=colors[alg], capsize=3, markersize=6, label=alg)
    for ri, reg in enumerate(regimes):
        ax.hlines(true_sparsity[reg], ri - 0.36, ri + 0.36, colors="black", linestyles=":", linewidth=1.4, label="True W Sparsity" if ri == 0 else None)
    ax.set_xticks(xs)
    ax.set_xticklabels(reg_labels)
    ax.set_ylim(0.0, 1.0)
    ax.set_ylabel("Hoyer Sparsity of W (SVD uses |W|)")
    ax.set_title("B. Part-Based Basis Sparsity (Median & IQR)")
    ax.grid(True, alpha=0.25)

    # Panel C: Runtime with IQR and clean ticks
    ax = axes[2]
    for ai, alg in enumerate(algs):
        meds = [results[r][alg]["runtime_median_ms"] for r in regimes]
        lo = [max(0.0, results[r][alg]["runtime_median_ms"] - results[r][alg]["runtime_p25_ms"]) for r in regimes]
        hi = [max(0.0, results[r][alg]["runtime_p75_ms"] - results[r][alg]["runtime_median_ms"]) for r in regimes]
        ax.errorbar(xs + offs[ai], meds, yerr=[lo, hi], fmt=markers[alg], color=colors[alg], capsize=3, markersize=6, label=alg)
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xticklabels(reg_labels)
    ax.yaxis.set_major_locator(FixedLocator([1, 2, 4, 8, 16]))
    ax.yaxis.set_major_formatter(FixedFormatter(["1", "2", "4", "8", "16"]))
    ax.set_ylabel("Single-Thread Runtime (ms, log)")
    ax.set_title("C. Solver Runtime (120 iters, 120×100, r=8)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, frameon=True, fontsize=8.0)
    fig.suptitle("Batch 18 P02 V2 — NMF Solvers (Wall-Clock Trace, NNDSVDa, NeNMF-PGD, 8 seeds)", fontweight="bold")
    fig.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(out_dir / "nmf_benchmark.png")
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    main()
