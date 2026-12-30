#!/usr/bin/env python3
"""Benchmark runner & V2 chart generator for Topic Modeling (P02)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from topic_models import (
    fit_lda_gibbs,
    fit_lsa_svd,
    fit_nmf_kl,
    generate_dirichlet_corpus,
    match_topics_cosine,
    topic_pmi_coherence,
)


def stats(vals: list[float]) -> dict:
    a = np.asarray(vals, dtype=np.float64)
    return {
        "med": float(np.median(a)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = [
        ("sparse_sharp", "Sparse Sharp\n(α=0.15,β=0.08)", 0.15, 0.08),
        ("moderate_mix", "Moderate Mix\n(α=0.40,β=0.15)", 0.40, 0.15),
        ("high_overlap", "High Overlap\n(α=0.80,β=0.35)", 0.80, 0.35),
    ]
    seeds = list(range(10, 22))  # 12 seeds
    models = ["LDA (Gibbs avg)", "NMF (KL-Div)", "LSA (TF-IDF SVD)"]

    results: dict[str, dict[str, dict]] = {}
    for rkey, _, alpha, beta in regimes:
        results[rkey] = {}
        cos = {m: [] for m in models}
        npmi = {m: [] for m in models}
        ms = {m: [] for m in models}
        for s in seeds:
            X_all, phi_true = generate_dirichlet_corpus(
                n_docs=180, vocab=75, n_topics=5, doc_len=55, alpha=alpha, beta=beta, seed=s
            )
            X_tr, X_te = X_all[:130], X_all[130:]  # Held-out split for NPMI
            # Intentionally use FIXED priors for LDA (no oracle leakage)
            t0 = time.perf_counter()
            phi_lda = fit_lda_gibbs(X_tr, 5, alpha=0.25, beta=0.12, iters=60, burn_in=25, thin=5, seed=s)
            ms[models[0]].append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            phi_nmf = fit_nmf_kl(X_tr, 5, iters=120, seed=s)
            ms[models[1]].append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            phi_lsa = fit_lsa_svd(X_tr, 5)
            ms[models[2]].append((time.perf_counter() - t0) * 1000.0)

            for m, phi_hat in zip(models, (phi_lda, phi_nmf, phi_lsa)):
                cos[m].append(match_topics_cosine(phi_true, phi_hat))
                npmi[m].append(topic_pmi_coherence(X_te, phi_hat, top_m=8))

        for m in models:
            results[rkey][m] = {
                "cos": stats(cos[m]),
                "npmi": stats(npmi[m]),
                "ms": stats(ms[m]),
            }

    metrics = {
        "n_seeds": len(seeds),
        "n_docs_train": 130,
        "n_docs_heldout": 50,
        "vocab": 75,
        "n_topics": 5,
        "lda_fixed_priors": {"alpha": 0.25, "beta": 0.12, "iters": 60, "burn_in": 25},
        "results": results,
    }
    (out_dir / "topic_metrics.json").write_text(json.dumps(metrics, indent=2))

    # Plot V2 (IQR error bars everywhere + dot-plot for log runtime)
    plt.rcParams.update({"font.size": 10})
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9))
    fig.suptitle(
        "Topic Modeling V2: Fixed-Prior Gibbs LDA vs KL-NMF vs Sign-Aligned LSA (12 seeds, Held-out NPMI)",
        fontsize=12.2, fontweight="bold", y=0.98,
    )
    colors = {"LDA (Gibbs avg)": "#2563eb", "NMF (KL-Div)": "#16a34a", "LSA (TF-IDF SVD)": "#ea580c"}
    x = np.arange(len(regimes))
    w = 0.25

    for panel_idx, (metric_key, ylabel, title) in enumerate([
        ("cos", "Hungarian-Matched Cosine (IQR)", "A. Ground-Truth Topic Recovery"),
        ("npmi", "Held-out Top-8 NPMI (IQR)", "B. Held-out Semantic Coherence"),
    ]):
        ax = axes[panel_idx]
        for mi, m in enumerate(models):
            meds = [results[rk][m][metric_key]["med"] for rk, _, _, _ in regimes]
            lo = [results[rk][m][metric_key]["med"] - results[rk][m][metric_key]["p25"] for rk, _, _, _ in regimes]
            hi = [results[rk][m][metric_key]["p75"] - results[rk][m][metric_key]["med"] for rk, _, _, _ in regimes]
            offs = x + (mi - 1) * w
            ax.bar(offs, meds, width=w, color=colors[m], alpha=0.88, label=m, zorder=3)
            ax.errorbar(offs, meds, yerr=[lo, hi], fmt="none", ecolor="#0f172a", capsize=3, lw=1.1, zorder=4)
        ax.set_xticks(x)
        ax.set_xticklabels([lbl for _, lbl, _, _ in regimes], fontsize=8.5)
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontweight="bold")
        ax.grid(axis="y", alpha=0.25, zorder=0)

    # Panel C: Log-scale horizontal dot-plot with IQR whiskers (moderate_mix)
    ax = axes[2]
    ys = np.arange(len(models))
    for yi, m in enumerate(models):
        st = results["moderate_mix"][m]["ms"]
        ax.errorbar(
            st["med"], yi, xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]],
            fmt="o", markersize=8, color=colors[m], ecolor="#0f172a", capsize=4, lw=1.5, zorder=4,
        )
        ax.text(st["p75"] * 1.18, yi, f"{st['med']:.2f} ms", va="center", fontsize=8.5, fontweight="bold")
    ax.set_xscale("log")
    ax.set_yticks(ys)
    ax.set_yticklabels(models, fontsize=9)
    ax.set_xlim(0.3, max(results["moderate_mix"][m]["ms"]["p75"] for m in models) * 6.0)
    ax.set_xlabel("Training Runtime (ms, Log scale, IQR)")
    ax.set_title("C. Runtime (moderate_mix, Pure-Python LDA)", fontweight="bold")
    ax.grid(True, which="both", axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.01), fontsize=9.5, frameon=True)
    fig.tight_layout(rect=[0, 0.07, 1, 0.93])
    fig.savefig(out_dir / "topic_benchmark.png", dpi=150)
    plt.close(fig)
    print("P02 V2 complete")


if __name__ == "__main__":
    main()
