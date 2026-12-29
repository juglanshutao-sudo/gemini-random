#!/usr/bin/env python3
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = pathlib.Path(__file__).resolve().parents[1]
data = json.loads((root / "evidence" / "ann_benchmark.json").read_text())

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
        lsh = [r for r in entry["runs"] if r["method"].startswith("LSH")][0]
        pq = [r for r in entry["runs"] if r["method"].startswith("PQ")][0]
        ax.plot([r["mean_nfe"] for r in hnsw], [r["recall_at_10"] for r in hnsw], f"{marker}-", color=col_h, lw=2, label=f"HNSW ({dist_name}, RC={entry['relative_contrast']:.2f})")
        ax.scatter([lsh["mean_nfe"]], [lsh["recall_at_10"]], marker=marker, s=70, color=col_l, label=f"LSH ({dist_name})")
        ax.scatter([pq["mean_nfe"]], [pq["recall_at_10"]], marker="s", s=55, color=col_p, label=f"PQ ({dist_name})")
    ax.set_title(f"ANN Pareto Frontier (d={d_val}, N=1500)")
    ax.set_xlabel("Mean Distance Evaluations (NFE, lower is faster)")
    ax.set_ylabel("Recall@10")
    ax.set_ylim(0, 1.05)
    ax.grid(True, alpha=0.4)
    ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(root / "evidence" / "ann_pareto.png", dpi=150)
plt.close(fig)
print("P03 plot saved.")
