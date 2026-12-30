"""Batch 17 P04 V2 Benchmark: Active Learning (Trapezoidal AUC, Balanced Acc, Incremental Coreset)."""
from __future__ import annotations

import gc
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from active_learning import (
    _fit_rbf_logistic,
    balanced_accuracy,
    make_al_dataset,
    predict_proba_rbf,
    select_batch,
)

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def trapz_auc(budgets: list[int], curve: np.ndarray) -> float:
    x = np.asarray(budgets, dtype=np.float64)
    return float(np.trapezoid(curve, x) / (x[-1] - x[0]))


def run_benchmark() -> None:
    regimes = ["concentric_rings", "rare_cluster_imbalanced", "four_clusters_xor"]
    strategies = ["Random", "Margin Uncertainty", "QBC (Committee)", "Greedy k-Center Coreset"]
    seeds = list(range(1, 13))
    n_pool, n_test = 400, 300
    init_n = 10
    batch_size = 8
    rounds = 8
    budgets = [init_n + r * batch_size for r in range(rounds + 1)]

    results = {}
    for reg in regimes:
        use_bal = reg == "rare_cluster_imbalanced"
        metric_name = "balanced_accuracy" if use_bal else "accuracy"
        per_s = {s: {"curves": [], "aucs": [], "q_ms": []} for s in strategies}
        oracle_scores = []

        for seed in seeds:
            Xp, yp, Xt, yt = make_al_dataset(reg, n_pool=n_pool, n_test=n_test, seed=seed)
            rng = np.random.default_rng(seed + 100)
            centers = Xp[rng.choice(len(Xp), size=48, replace=False)]

            # Full-pool supervised ceiling
            w_full = _fit_rbf_logistic(Xp, yp, centers, steps=80)
            p_full = (predict_proba_rbf(Xt, centers, w_full) >= 0.5).astype(float)
            oracle_scores.append(balanced_accuracy(yt, p_full) if use_bal else float(np.mean(p_full == yt)))

            pos_idx = np.where(yp == 1)[0]
            neg_idx = np.where(yp == 0)[0]
            # Realistic prior-matched seed: 2 pos / 8 neg on 15% imbalanced, 5/5 on balanced
            n_pos_init = 2 if use_bal else 5
            init_labeled = list(rng.choice(pos_idx, size=n_pos_init, replace=False)) + list(
                rng.choice(neg_idx, size=init_n - n_pos_init, replace=False)
            )
            init_labeled = [int(i) for i in init_labeled]

            for s in strategies:
                labeled = list(init_labeled)
                unlabeled = [i for i in range(len(Xp)) if i not in set(labeled)]
                curve = []
                for r_idx in range(rounds + 1):
                    w = _fit_rbf_logistic(Xp[labeled], yp[labeled], centers, steps=80)
                    pred = (predict_proba_rbf(Xt, centers, w) >= 0.5).astype(float)
                    sc = balanced_accuracy(yt, pred) if use_bal else float(np.mean(pred == yt))
                    curve.append(sc)
                    if r_idx < rounds:
                        gc.disable()
                        t0 = time.perf_counter()
                        picked = select_batch(s, Xp, labeled, yp[labeled], unlabeled, centers, batch_size, seed=seed * 31 + r_idx)
                        per_s[s]["q_ms"].append((time.perf_counter() - t0) * 1000.0)
                        gc.enable()
                        labeled.extend(picked)
                        pset = set(picked)
                        unlabeled = [i for i in unlabeled if i not in pset]
                c_arr = np.array(curve)
                per_s[s]["curves"].append(curve)
                per_s[s]["aucs"].append(trapz_auc(budgets, c_arr))

        results[reg] = {
            "metric": metric_name,
            "full_pool_ceiling_median": float(np.median(oracle_scores)),
            "strategies": {},
        }
        for s in strategies:
            curves = np.array(per_s[s]["curves"])
            aucs = np.array(per_s[s]["aucs"])
            results[reg]["strategies"][s] = {
                "score_median": [float(x) for x in np.median(curves, axis=0)],
                "score_p25": [float(x) for x in np.percentile(curves, 25, axis=0)],
                "score_p75": [float(x) for x in np.percentile(curves, 75, axis=0)],
                "trapz_auc_median": float(np.median(aucs)),
                "trapz_auc_p25": float(np.percentile(aucs, 25)),
                "trapz_auc_p75": float(np.percentile(aucs, 75)),
                "final_score_median": float(np.median(curves[:, -1])),
                "query_ms_per_round_median": float(np.median(per_s[s]["q_ms"])),
            }

    payload = {
        "budgets": budgets,
        "seeds": len(seeds),
        "n_pool": n_pool,
        "n_test": n_test,
        "transductive_rbf_centers": 48,
        "regimes": results,
    }
    (RESULTS_DIR / "al_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # V2 Chart: Per-panel ylim, full-pool ceiling line, Balanced Acc on B, shared external legend
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.4), dpi=160)
    colors = {
        "Random": "#6b7280",
        "Margin Uncertainty": "#2563eb",
        "QBC (Committee)": "#ea580c",
        "Greedy k-Center Coreset": "#16a34a",
    }
    markers = {"Random": "^", "Margin Uncertainty": "o", "QBC (Committee)": "s", "Greedy k-Center Coreset": "D"}
    titles = {
        "concentric_rings": ("A. Concentric Rings (Accuracy)", "Test Accuracy (Median & IQR)"),
        "rare_cluster_imbalanced": ("B. Rare Cluster 15% Pos (Balanced Acc)", "Balanced Accuracy (Median & IQR)"),
        "four_clusters_xor": ("C. Four-Cluster XOR (Accuracy)", "Test Accuracy (Median & IQR)"),
    }

    handles = []
    legend_labels = []
    for p_idx, (ax, reg) in enumerate(zip(axes, regimes)):
        lows, highs = [], []
        for s in strategies:
            d = results[reg]["strategies"][s]
            med = d["score_median"]
            p25, p75 = d["score_p25"], d["score_p75"]
            lows.append(min(p25))
            highs.append(max(p75))
            line, = ax.plot(budgets, med, marker=markers[s], color=colors[s], linewidth=2.0)
            ax.fill_between(budgets, p25, p75, color=colors[s], alpha=0.14)
            if p_idx == 0:
                handles.append(line)
                qms = d["query_ms_per_round_median"]
                legend_labels.append(f"{s} ({qms:.2f} ms/round)")
        ceil = results[reg]["full_pool_ceiling_median"]
        h_ceil = ax.axhline(ceil, color="#111827", linestyle="--", linewidth=1.1, label=f"Full-Pool Ceiling ({ceil:.3f})")
        if reg == "rare_cluster_imbalanced":
            ax.axhline(0.50, color="#9ca3af", linestyle=":", linewidth=1.1, label="Trivial Majority Baseline (0.50)")
        ax.set_ylim(max(0.45, min(lows) - 0.04), min(1.01, max(max(highs), ceil) + 0.02))
        ax.set_xlabel("Labeled Pool Budget")
        ax.set_ylabel(titles[reg][1])
        ax.set_title(titles[reg][0])
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=7.5, loc="lower right", framealpha=0.92)

    fig.suptitle(
        f"Batch 17 P04 V2 — Active Learning Query Strategies ({len(seeds)} seeds, n_pool={n_pool}, n_test={n_test}, True Trapezoidal AUC)",
        fontsize=11.5, fontweight="bold", y=0.98
    )
    fig.legend(
        handles, legend_labels, loc="lower center", ncol=4, fontsize=8.3,
        frameon=True, bbox_to_anchor=(0.5, 0.01)
    )
    plt.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(RESULTS_DIR / "al_benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
