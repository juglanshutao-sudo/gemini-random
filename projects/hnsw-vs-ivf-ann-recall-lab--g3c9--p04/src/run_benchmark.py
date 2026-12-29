"""Benchmark Exact, IVF-Flat, LSH, and HNSW Recall@10 vs Distance Computations."""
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

    # IVF-Flat
    t0 = time.perf_counter()
    ivf = IVFFlat(base, nlist=64, n_iter=12, seed=42)
    ivf_build = time.perf_counter() - t0
    for nprobe in [1, 2, 4, 8, 16, 32]:
        t1 = time.perf_counter()
        recs, evals = [], []
        for q, tr in zip(queries, truths):
            pred, ev = ivf.search(q, k=k, nprobe=nprobe)
            recs.append(recall_at_k(pred, tr, k))
            evals.append(ev)
        q_ms = (time.perf_counter() - t1) * 1000.0 / len(queries)
        rows.append({
            "method": "IVF-Flat", "param": f"nprobe={nprobe}", "build_s": round(ivf_build, 3),
            "recall_at_10": round(float(np.mean(recs)), 4),
            "avg_dist_evals": round(float(np.mean(evals)), 1),
            "avg_query_ms": round(q_ms, 4),
        })

    # LSH
    for ntables in [4, 8, 16, 24]:
        t0 = time.perf_counter()
        lsh = LSHRandomHyperplane(base, num_tables=ntables, bits=9, seed=42)
        lsh_build = time.perf_counter() - t0
        t1 = time.perf_counter()
        recs, evals = [], []
        for q, tr in zip(queries, truths):
            pred, ev = lsh.search(q, k=k)
            recs.append(recall_at_k(pred, tr, k))
            evals.append(ev)
        q_ms = (time.perf_counter() - t1) * 1000.0 / len(queries)
        rows.append({
            "method": "LSH-SimHash", "param": f"L={ntables},b=9", "build_s": round(lsh_build, 3),
            "recall_at_10": round(float(np.mean(recs)), 4),
            "avg_dist_evals": round(float(np.mean(evals)), 1),
            "avg_query_ms": round(q_ms, 4),
        })

    # HNSW
    t0 = time.perf_counter()
    hnsw = HNSWGraph(base, M=12, ef_construction=40, seed=42)
    hnsw_build = time.perf_counter() - t0
    for ef in [12, 24, 48, 96, 160]:
        t1 = time.perf_counter()
        recs, evals = [], []
        for q, tr in zip(queries, truths):
            pred, ev = hnsw.search(q, k=k, ef_search=ef)
            recs.append(recall_at_k(pred, tr, k))
            evals.append(ev)
        q_ms = (time.perf_counter() - t1) * 1000.0 / len(queries)
        rows.append({
            "method": "HNSW", "param": f"ef={ef}", "build_s": round(hnsw_build, 3),
            "recall_at_10": round(float(np.mean(recs)), 4),
            "avg_dist_evals": round(float(np.mean(evals)), 1),
            "avg_query_ms": round(q_ms, 4),
        })

    with open(out_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump({"results": rows}, f, indent=2)
    with open(out_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(8.8, 5.2), dpi=150)
    styles = {
        "IVF-Flat": ("#2980b9", "o-"),
        "LSH-SimHash": ("#e67e22", "s--"),
        "HNSW": ("#16a085", "^-"),
    }
    for m, (col, fmt) in styles.items():
        sub = [r for r in rows if r["method"] == m]
        xs = [r["avg_dist_evals"] for r in sub]
        ys = [r["recall_at_10"] for r in sub]
        ax.plot(xs, ys, fmt, color=col, linewidth=2.2, markersize=7, label=m)
        for r in sub:
            ax.annotate(r["param"], (r["avg_dist_evals"], r["recall_at_10"]),
                        textcoords="offset points", xytext=(5, -10), fontsize=7.5, color=col)
    ax.axvline(4000, color="#7f8c8d", linestyle=":", linewidth=1.2, label="Exact Scan (4000 evals)")
    ax.set_xscale("log")
    ax.set_xlabel("Average Distance Computations per Query (log scale)")
    ax.set_ylabel("k-Recall@10")
    ax.set_ylim(0.0, 1.05)
    ax.set_title("ANN Pareto Frontier: Recall@10 vs Distance Computations (N=4000, d=64, 40 Clusters)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(out_dir / "ann_pareto.png", bbox_inches="tight")
    plt.close(fig)
    print(f"P04 benchmark complete: {len(rows)} rows written.")


if __name__ == "__main__":
    main()
