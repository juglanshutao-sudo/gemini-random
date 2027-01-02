"""Benchmark Exact, IVF-Flat, LSH (b=6 tuned), and HNSW: Recall@10 vs Evals & Wall Latency (V2)."""
from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ann_indexes import make_clustered_dataset, ExactBruteForce, IVFFlat, LSHRandomHyperplane, HNSWGraph


def recall_at_k(pred: np.ndarray, truth: np.ndarray, k: int = 10) -> float:
    return len(set(pred.tolist()) & set(truth.tolist())) / float(k)


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    base, queries = make_clustered_dataset(n_base=4000, n_queries=120, dim=64, n_clusters=40, seed=42)
    k = 10

    exact = ExactBruteForce(base)
    t0 = time.perf_counter()
    truths = [exact.search(q, k)[0] for q in queries]
    exact_ms = (time.perf_counter() - t0) * 1000.0 / len(queries)

    rows = [{
        "method": "ExactBruteForce", "param": "full", "build_s": 0.0,
        "recall_at_10": 1.0, "avg_dist_evals": float(len(base)),
        "avg_query_ms": round(exact_ms, 4),
    }]

    t0 = time.perf_counter()
    ivf = IVFFlat(base, nlist=64, n_iter=12, seed=42)
    ivf_build = time.perf_counter() - t0
    for nprobe in [1, 2, 4, 8, 16, 32]:
        t1 = time.perf_counter()
        recs, evals = [], []
        for q, tr in zip(queries, truths):
            pred, ev = ivf.search(q, k=k, nprobe=nprobe)
            recs.append(recall_at_k(pred, tr, k)); evals.append(ev)
        rows.append({
            "method": "IVF-Flat", "param": f"nprobe={nprobe}", "build_s": round(ivf_build, 3),
            "recall_at_10": round(float(np.mean(recs)), 4),
            "avg_dist_evals": round(float(np.mean(evals)), 1),
            "avg_query_ms": round((time.perf_counter() - t1) * 1000.0 / len(queries), 4),
        })

    # Tuned b=6 so LSH spans higher recall band fairly
    for ntables in [4, 8, 16, 28]:
        t0 = time.perf_counter()
        lsh = LSHRandomHyperplane(base, num_tables=ntables, bits=6, seed=42)
        lsh_build = time.perf_counter() - t0
        t1 = time.perf_counter()
        recs, evals = [], []
        for q, tr in zip(queries, truths):
            pred, ev = lsh.search(q, k=k)
            recs.append(recall_at_k(pred, tr, k)); evals.append(ev)
        rows.append({
            "method": "LSH-SimHash", "param": f"L={ntables},b=6", "build_s": round(lsh_build, 3),
            "recall_at_10": round(float(np.mean(recs)), 4),
            "avg_dist_evals": round(float(np.mean(evals)), 1),
            "avg_query_ms": round((time.perf_counter() - t1) * 1000.0 / len(queries), 4),
        })

    t0 = time.perf_counter()
    hnsw = HNSWGraph(base, M=12, ef_construction=40, seed=42)
    hnsw_build = time.perf_counter() - t0
    for ef in [12, 24, 48, 96, 160]:
        t1 = time.perf_counter()
        recs, evals = [], []
        for q, tr in zip(queries, truths):
            pred, ev = hnsw.search(q, k=k, ef_search=ef)
            recs.append(recall_at_k(pred, tr, k)); evals.append(ev)
        rows.append({
            "method": "HNSW", "param": f"ef={ef}", "build_s": round(hnsw_build, 3),
            "recall_at_10": round(float(np.mean(recs)), 4),
            "avg_dist_evals": round(float(np.mean(evals)), 1),
            "avg_query_ms": round((time.perf_counter() - t1) * 1000.0 / len(queries), 4),
        })

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"results": rows}, f, indent=2)
    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader(); writer.writerows(rows)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0), dpi=150)
    styles = {"IVF-Flat": ("#2980b9", "o-"), "LSH-SimHash": ("#e67e22", "s--"), "HNSW": ("#16a085", "^-")}
    for m, (col, fmt) in styles.items():
        sub = [r for r in rows if r["method"] == m]
        axes[0].plot([r["avg_dist_evals"] for r in sub], [r["recall_at_10"] for r in sub], fmt, color=col, lw=2.2, ms=6.5, label=m)
        axes[1].plot([r["avg_query_ms"] for r in sub], [r["recall_at_10"] for r in sub], fmt, color=col, lw=2.2, ms=6.5, label=m)
    axes[0].axvline(4000, color="#7f8c8d", ls=":", label="Exact Scan (4000)")
    axes[0].set_xscale("log"); axes[0].set_xlabel("Distance + Hash Evals / Query (log)"); axes[0].set_ylabel("k-Recall@10")
    axes[0].set_title("Algorithmic Work Frontier (Evals)")
    axes[0].set_ylim(0, 1.05); axes[0].grid(True, which="both", alpha=0.25); axes[0].legend(loc="lower right")

    axes[1].axvline(exact_ms, color="#7f8c8d", ls=":", label=f"Exact NumPy ({exact_ms:.2f} ms)")
    axes[1].set_xscale("log"); axes[1].set_xlabel("Python Wall-Clock Latency (ms / query, log)"); axes[1].set_ylabel("k-Recall@10")
    axes[1].set_title("Python Vectorized vs Scalar Graph Latency")
    axes[1].set_ylim(0, 1.05); axes[1].grid(True, which="both", alpha=0.25); axes[1].legend(loc="lower right")

    fig.suptitle("ANN Pareto Frontier (V2): Algorithmic Evals vs Python Wall-Clock Reality (N=4000, d=64)", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "ann_pareto.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P04 V2 benchmark complete: {len(rows)} rows written.")


if __name__ == "__main__":
    main()
