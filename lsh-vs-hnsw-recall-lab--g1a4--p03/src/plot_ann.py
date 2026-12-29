#!/usr/bin/env python3
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = pathlib.Path(__file__).resolve().parents[1]
raw = json.loads((root / "evidence" / "ann_benchmark.json").read_text())
data = raw["grid_2x2"]

plt.rcParams.update({"figure.facecolor": "#0f1419", "axes.facecolor": "#151c24",
                     "axes.edgecolor": "#304050", "axes.labelcolor": "#e6edf3",
                     "xtick.color": "#9fb0c0", "ytick.color": "#9fb0c0",
                     "text.color": "#e6edf3", "grid.color": "#263340"})

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for ax, d_val in zip(axes, [32, 128]):
    for dist_name, marker, col_h, col_l, col_p in [
        ("clustered", "o", "#a855f7", "#38bdf8", "#34d399"),
        ("uniform", "x", "#f59e0b", "#ef4444", "#fb7185"),
    ]:
        entry = [e for e in data if e["d"] == d_val and e["distribution"] == dist_name][0]
        hnsw = [r for r in entry["runs"] if r["method"].startswith("HNSW")]
        lsh = [r for r in entry["runs"] if r["method"].startswith("LSH")]
        pq = [r for r in entry["runs"] if r["method"].startswith("PQ")]
        ax.plot([r["mean_nfe"] for r in hnsw], [r["recall_at_10"] for r in hnsw], f"{marker}-", color=col_h, lw=2.2, label=f"HNSW-Alg4 ({dist_name}, RC={entry['relative_contrast']:.2f})")
        ax.plot([r["mean_nfe"] for r in lsh], [r["recall_at_10"] for r in lsh], f"{marker}--", color=col_l, lw=1.4, label=f"LSH sweep ({dist_name})")
        ax.plot([r["mean_nfe"] for r in pq], [r["recall_at_10"] for r in pq], "s:", color=col_p, lw=1.4, label=f"PQ sweep ({dist_name})")
    ax.set_title(f"ANN Full Pareto Frontier (d={d_val}, N=2000)")
    ax.set_xlabel("Mean Distance Evaluations (NFE, lower is faster)")
    ax.set_ylabel("Recall@10")
    ax.set_ylim(0, 1.05)
    ax.grid(True, alpha=0.4)
    ax.legend(fontsize=7.5)
fig.tight_layout()
fig.savefig(root / "evidence" / "ann_pareto.png", dpi=150)
plt.close(fig)
print("P03 plot updated.")
