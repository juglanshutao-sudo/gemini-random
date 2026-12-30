"""Benchmark for Pool-Based Active Learning: Learning Curves (Accuracy vs Label Budget) & Query Latency."""
from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from active_learning import select_batch, generate_al_dataset, _fit_rbf_logistic, _predict_proba


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["concentric_rings", "rare_cluster_imbalanced", "four_clusters_xor"]
    strategies = ["Random", "Margin Uncertainty", "QBC (Committee)", "Greedy k-Center Coreset"]
    seeds = list(range(501, 513))
    init_size, batch_size, n_rounds = 10, 8, 8
    budgets = [init_size + r * batch_size for r in range(n_rounds + 1)]

    metrics = {"metadata": {"seeds": seeds, "budgets": budgets, "n_pool": 400, "n_test": 300}, "regimes": {}}

    for reg in regimes:
        metrics["regimes"][reg] = {}
        for st in strategies:
            curves = np.zeros((len(seeds), len(budgets)), dtype=np.float64)
            query_ms = []
            for s_i, sd in enumerate(seeds):
                rng = np.random.default_rng(sd)
                Xp, yp, Xt, yt = generate_al_dataset(reg, n_pool=400, n_test=300, seed=sd)
                basis = Xp[rng.choice(len(Xp), size=48, replace=False)]
                # Stratified initial seed (at least 2 from each class)
                pos_idx = np.where(yp == 1)[0]
                neg_idx = np.where(yp == 0)[0]
                init_pos = rng.choice(pos_idx, size=min(3, len(pos_idx)), replace=False).tolist()
                init_neg = rng.choice(neg_idx, size=init_size - len(init_pos), replace=False).tolist()
                labeled = init_pos + init_neg
                unlabeled = [i for i in range(len(Xp)) if i not in set(labeled)]

                for r_i in range(n_rounds + 1):
                    w = _fit_rbf_logistic(Xp[labeled], yp[labeled], basis)
                    acc = float(np.mean((_predict_proba(Xt, basis, w) >= 0.5) == yt))
                    curves[s_i, r_i] = acc
                    if r_i < n_rounds:
                        t0 = time.perf_counter()
                        picked = select_batch(st, Xp, yp, labeled, unlabeled, basis, batch_size, rng)
                        query_ms.append((time.perf_counter() - t0) * 1000.0)
                        picked_set = set(picked)
                        labeled.extend(picked)
                        unlabeled = [u for u in unlabeled if u not in picked_set]

            metrics["regimes"][reg][st] = {
                "acc_median": [round(float(x), 4) for x in np.median(curves, axis=0)],
                "acc_p25": [round(float(x), 4) for x in np.percentile(curves, 25, axis=0)],
                "acc_p75": [round(float(x), 4) for x in np.percentile(curves, 75, axis=0)],
                "final_acc_median": round(float(np.median(curves[:, -1])), 4),
                "auc_learning_curve": round(float(np.mean(np.median(curves, axis=0))), 4),
                "query_median_ms": round(float(np.median(query_ms)), 4),
            }

    (out_dir / "al_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0), dpi=160)
    colors = {"Random": "#64748b", "Margin Uncertainty": "#2563eb", "QBC (Committee)": "#dc2626", "Greedy k-Center Coreset": "#059669"}
    markers = {"Random": "o", "Margin Uncertainty": "s", "QBC (Committee)": "^", "Greedy k-Center Coreset": "D"}
    titles = [
        ("concentric_rings", "A. Concentric Rings (Nonlinear Boundary)"),
        ("rare_cluster_imbalanced", "B. Rare Cluster (15% Positive Imbalance)"),
        ("four_clusters_xor", "C. Four-Cluster XOR (Multi-Modal)"),
    ]
    for ax, (reg, title) in zip(axes, titles):
        for st in strategies:
            d = metrics["regimes"][reg][st]
            ax.plot(budgets, d["acc_median"], marker=markers[st], color=colors[st], lw=1.9, label=f"{st} ({d['query_median_ms']:.1f}ms)")
            ax.fill_between(budgets, d["acc_p25"], d["acc_p75"], color=colors[st], alpha=0.14)
        ax.set_title(title)
        ax.set_xlabel("Labeled Pool Budget")
        ax.set_ylabel("Held-Out Test Accuracy (Median & IQR)")
        ax.set_ylim(0.55, 1.02)
        ax.legend(fontsize=7.3, loc="lower right")

    fig.suptitle("Pool-Based Active Learning (12 seeds, RBF Logistic): Label Efficiency & Query Cost", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "al_benchmark.png")
    plt.close(fig)
    print("P04 benchmark complete.")


if __name__ == "__main__":
    main()
