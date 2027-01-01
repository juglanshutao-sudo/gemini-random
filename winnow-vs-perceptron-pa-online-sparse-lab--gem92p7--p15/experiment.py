#!/usr/bin/env python3
"""Exploratory R&D (P15): Balanced Winnow vs Perceptron vs Passive-Aggressive (PA-I) vs Online Logistic SGD
on Sparse (k=8, d=256) vs Dense (k=128, d=256) online linear classification (12 seeds, df=11, t_crit=2.201).
"""
import json
import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(9261, 9273))
T_CRIT = 2.201
EN_VERDICT = {"成立": "Confirmed", "有条件成立": "Conditionally Confirmed", "部分成立": "Partially Confirmed", "已否证": "Refuted"}
D = 256
T_ROUNDS = 1200


def gen_stream(seed, k_rel):
    rng = np.random.default_rng(seed)
    w_true = np.zeros(D, dtype=float)
    active = rng.choice(D, size=k_rel, replace=False)
    w_true[active] = rng.choice([-1.0, 1.0], size=k_rel)
    # Binary {0, 1} inputs with density ~0.25, margin-filtered so linearly separable
    X = np.empty((T_ROUNDS, D), dtype=float)
    y = np.empty(T_ROUNDS, dtype=int)
    idx = 0
    while idx < T_ROUNDS:
        x = (rng.random(D) < 0.25).astype(float)
        score = float(np.dot(w_true, x))
        if abs(score) >= 0.5:
            X[idx] = x
            y[idx] = 1 if score > 0 else -1
            idx += 1
    return X, y


def run_winnow(X, y, eta=1.6):
    wp = np.ones(D, dtype=float) / D
    wn = np.ones(D, dtype=float) / D
    mistakes = 0
    for x, yi in zip(X, y):
        pred = 1 if float(np.dot(wp - wn, x)) >= 0.0 else -1
        if pred != yi:
            mistakes += 1
            mask = x > 0.5
            if yi == 1:
                wp[mask] *= eta
                wn[mask] /= eta
            else:
                wp[mask] /= eta
                wn[mask] *= eta
            s = wp.sum() + wn.sum()
            wp /= s
            wn /= s
    return mistakes


def run_perceptron(X, y):
    w = np.zeros(D, dtype=float)
    mistakes = 0
    for x, yi in zip(X, y):
        pred = 1 if float(np.dot(w, x)) >= 0.0 else -1
        if pred != yi:
            mistakes += 1
            w += yi * x
    return mistakes


def run_pa1(X, y, C=1.0):
    w = np.zeros(D, dtype=float)
    mistakes = 0
    for x, yi in zip(X, y):
        margin = float(np.dot(w, x))
        pred = 1 if margin >= 0.0 else -1
        if pred != yi:
            mistakes += 1
        loss = max(0.0, 1.0 - yi * margin)
        if loss > 0.0:
            norm2 = float(np.dot(x, x)) + 1e-12
            tau = min(C, loss / norm2)
            w += tau * yi * x
    return mistakes


def run_sgd_logistic(X, y, lr=0.15):
    w = np.zeros(D, dtype=float)
    mistakes = 0
    for x, yi in zip(X, y):
        z = float(np.dot(w, x))
        pred = 1 if z >= 0.0 else -1
        if pred != yi:
            mistakes += 1
        yz = max(-30.0, min(30.0, yi * z))
        prob_err = 1.0 / (1.0 + math.exp(yz))
        w += lr * prob_err * yi * x
    return mistakes


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(d.mean())
    var_d = float(d.var(ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e6, mean_d)
        sd_d = 0.0
    else:
        sd_d = math.sqrt(var_d)
        t_stat = mean_d / (sd_d / math.sqrt(len(d)))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": float(t_stat), "significant": bool(abs(t_stat) > T_CRIT)}


def run():
    algos = [
        ("Balanced Winnow", run_winnow),
        ("Perceptron", run_perceptron),
        ("PA-I", run_pa1),
        ("Logistic SGD", run_sgd_logistic),
    ]
    sparse_m = {n: [] for n, _ in algos}
    dense_m = {n: [] for n, _ in algos}

    for seed in SEEDS:
        Xs, ys = gen_stream(seed, k_rel=8)
        Xd, yd = gen_stream(seed + 500, k_rel=128)
        for name, fn in algos:
            sparse_m[name].append(int(fn(Xs, ys)))
            dense_m[name].append(int(fn(Xd, yd)))

    summary = {
        "sparse_k8": {n: {"mean_mistakes": float(np.mean(sparse_m[n])), "std": float(np.std(sparse_m[n], ddof=1))} for n, _ in algos},
        "dense_k128": {n: {"mean_mistakes": float(np.mean(dense_m[n])), "std": float(np.std(dense_m[n], ddof=1))} for n, _ in algos},
    }
    tests = {
        "sparse_winnow_vs_perceptron": paired_t(sparse_m["Balanced Winnow"], sparse_m["Perceptron"]),
        "sparse_winnow_vs_pa1": paired_t(sparse_m["Balanced Winnow"], sparse_m["PA-I"]),
        "dense_winnow_vs_perceptron": paired_t(dense_m["Balanced Winnow"], dense_m["Perceptron"]),
        "dense_winnow_vs_pa1": paired_t(dense_m["Balanced Winnow"], dense_m["PA-I"]),
    }

    winnow_wins_sparse = (
        tests["sparse_winnow_vs_perceptron"]["significant"] and tests["sparse_winnow_vs_perceptron"]["mean_diff"] < 0
        and tests["sparse_winnow_vs_pa1"]["significant"] and tests["sparse_winnow_vs_pa1"]["mean_diff"] < 0
    )
    additive_beats_dense = (
        tests["dense_winnow_vs_pa1"]["significant"] and tests["dense_winnow_vs_pa1"]["mean_diff"] > 0
    )
    if winnow_wins_sparse and additive_beats_dense:
        verdict = "有条件成立"
    elif winnow_wins_sparse:
        verdict = "成立"
    else:
        verdict = "部分成立"

    out = {
        "seeds": SEEDS, "d": D, "t_rounds": T_ROUNDS, "t_crit_df11": T_CRIT,
        "summary": summary, "paired_t_tests": tests, "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.5), dpi=140)
    names = [n for n, _ in algos]
    short = ["Balanced\nWinnow", "Perceptron", "PA-I", "Logistic\nSGD"]
    colors = ["#2563eb", "#f59e0b", "#10b981", "#8b5cf6"]

    for ax, key, title in [
        (axes[0], "sparse_k8", f"Sparse Target (k=8 / d={D}, T={T_ROUNDS})"),
        (axes[1], "dense_k128", f"Dense Target (k=128 / d={D}, T={T_ROUNDS})"),
    ]:
        means = [summary[key][n]["mean_mistakes"] for n in names]
        stds = [summary[key][n]["std"] for n in names]
        ax.bar(short, means, yerr=stds, capsize=4, color=colors, edgecolor="#111827")
        ax.set_title(title, fontsize=10.5, pad=8)
        ax.set_ylabel("Cumulative Mistakes (Lower Better)")
        ax.set_ylim(0, max(v + e for v, e in zip(means, stds)) * 1.22)
        ax.grid(axis="y", alpha=0.3)
        for i, v in enumerate(means):
            ax.text(i, v + stds[i] + max(means)*0.03, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5)

    fig.suptitle(f"P15: Balanced Winnow vs Additive Online Learners (12 Seeds, Verdict: {EN_VERDICT[verdict]})", fontsize=11.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict}, Sparse Winnow={summary['sparse_k8']['Balanced Winnow']['mean_mistakes']:.1f} Perc={summary['sparse_k8']['Perceptron']['mean_mistakes']:.1f} PA1={summary['sparse_k8']['PA-I']['mean_mistakes']:.1f} | Dense Winnow={summary['dense_k128']['Balanced Winnow']['mean_mistakes']:.1f} PA1={summary['dense_k128']['PA-I']['mean_mistakes']:.1f}")


if __name__ == "__main__":
    run()
