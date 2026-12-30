"""Topic Modeling Benchmark (Batch g21a P02 V1)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from topic_models import generate_dirichlet_corpus, fit_lda_gibbs, fit_nmf_kl, fit_lsa_svd, topic_recovery_cosine, topic_pmi_coherence


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = [
        ("sparse_sharp", 0.15, 0.08),
        ("moderate_mix", 0.40, 0.15),
        ("high_overlap", 0.80, 0.35),
    ]
    methods = ["LDA (Collapsed Gibbs)", "NMF (KL-Div)", "LSA (TF-IDF SVD)"]
    seeds = 6
    results = {}

    for rname, alpha, beta in regimes:
        results[rname] = {}
        corpora = [generate_dirichlet_corpus(140, 75, 5, 55, alpha=alpha, beta=beta, seed=200 + s) for s in range(seeds)]
        for m in methods:
            coss, npmis, ms_list = [], [], []
            for s, (X, phi_true, _) in enumerate(corpora):
                t0 = time.perf_counter()
                if m.startswith("LDA"):
                    phi_hat = fit_lda_gibbs(X, 5, alpha=alpha, beta=beta, iters=30, seed=s)
                elif m.startswith("NMF"):
                    phi_hat = fit_nmf_kl(X, 5, iters=80, seed=s)
                else:
                    phi_hat = fit_lsa_svd(X, 5)
                ms_list.append((time.perf_counter() - t0) * 1000.0)
                coss.append(topic_recovery_cosine(phi_true, phi_hat))
                npmis.append(topic_pmi_coherence(X, phi_hat, top_m=8))
            results[rname][m] = {
                "cos_med": float(np.median(coss)),
                "cos_p25": float(np.percentile(coss, 25)),
                "cos_p75": float(np.percentile(coss, 75)),
                "npmi_med": float(np.median(npmis)),
                "ms_med": float(np.median(ms_list)),
            }

    (out_dir / "topic_metrics.json").write_text(json.dumps({"seeds": seeds, "regimes": results}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.9), dpi=150)
    colors = ["#1f77b4", "#2ca02c", "#ff7f0e"]
    rlabels = ["Sparse Sharp\n(α=0.15,β=0.08)", "Moderate Mix\n(α=0.40,β=0.15)", "High Overlap\n(α=0.80,β=0.35)"]
    x = np.arange(len(regimes))
    w = 0.24

    for ax_idx, (mkey, title, ylabel) in enumerate([
        ("cos_med", "A. Ground-Truth Topic Recovery (Cosine)", "Hungarian-Matched Cosine"),
        ("npmi_med", "B. Top-8 Word Coherence (NPMI)", "Mean NPMI Coherence"),
    ]):
        ax = axes[ax_idx]
        for mi, m in enumerate(methods):
            vals = [results[r[0]][m][mkey] for r in regimes]
            ax.bar(x + (mi - 1) * w, vals, width=w, color=colors[mi], label=m, alpha=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(rlabels, fontsize=8)
        ax.set_title(title, fontweight="bold")
        ax.set_ylabel(ylabel)
        ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    ms_vals = [results["moderate_mix"][m]["ms_med"] for m in methods]
    bars = ax.barh(methods, ms_vals, color=colors, alpha=0.9)
    ax.set_xscale("log")
    ax.set_xlim(right=max(ms_vals) * 14.0)
    ax.set_title("C. Training Runtime (Log Scale)", fontweight="bold")
    ax.set_xlabel("Median Runtime (ms)")
    for b, v in zip(bars, ms_vals):
        ax.text(v * 1.18, b.get_y() + b.get_height() / 2, f"{v:.2f} ms", va="center", fontsize=8.5)
    ax.grid(True, which="both", axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=True, fontsize=8.5, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Topic Modeling: Collapsed Gibbs LDA vs KL-NMF vs TF-IDF LSA (Batch g21a P02)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "topic_benchmark.png", dpi=150)
    plt.close(fig)
    print("P02 V1 benchmark complete.")


if __name__ == "__main__":
    main()
