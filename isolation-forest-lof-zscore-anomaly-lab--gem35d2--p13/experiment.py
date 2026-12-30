#!/usr/bin/env python3
"""Exploratory R&D (P13): Unsupervised Anomaly Detection (Z-Score, Mahalanobis, LOF, Isolation-Forest)."""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3501, 3513))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(d))) if sd_d > 1e-15 else (float("inf") if mean_d > 0 else float("-inf"))
    wins = int(np.sum(d > 0))
    return {"mean_diff": round(mean_d, 5), "sd_diff": round(sd_d, 5), "t_stat": round(t_stat, 4), "wins": wins, "n": len(d), "significant": abs(t_stat) > T_CRIT}

def auroc(y_true, scores):
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(scores, dtype=float)
    pos = s[y == 1]
    neg = s[y == 0]
    # Exact Mann-Whitney U
    diff = pos[:, None] - neg[None, :]
    return float(np.mean((diff > 0) + 0.5 * (diff == 0)))

def score_zscore(X):
    mu = np.mean(X, axis=0)
    sd = np.std(X, axis=0) + 1e-9
    return np.linalg.norm((X - mu) / sd, axis=1)

def score_mahalanobis(X):
    mu = np.mean(X, axis=0)
    cov = np.cov(X, rowvar=False) + 1e-6 * np.eye(X.shape[1])
    inv = np.linalg.inv(cov)
    D = X - mu
    return np.sqrt(np.maximum(np.sum((D @ inv) * D, axis=1), 0.0))

def score_lof(X, k=15):
    N = X.shape[0]
    dist = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2)
    np.fill_diagonal(dist, np.inf)
    idx = np.argpartition(dist, k, axis=1)[:, :k]
    kdist = np.max(np.take_along_axis(dist, idx, axis=1), axis=1)
    lrd = np.zeros(N)
    for i in range(N):
        nbrs = idx[i]
        reach = np.maximum(dist[i, nbrs], kdist[nbrs])
        lrd[i] = k / (np.sum(reach) + 1e-12)
    lof = np.zeros(N)
    for i in range(N):
        lof[i] = float(np.mean(lrd[idx[i]]) / (lrd[i] + 1e-12))
    return lof

def _c_factor(n):
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (math.log(n - 1) + 0.5772156649) - 2.0 * (n - 1) / n

def _build_itree(X, rng, depth, max_depth):
    n = X.shape[0]
    if depth >= max_depth or n <= 1:
        return ("leaf", n)
    feat = int(rng.integers(0, X.shape[1]))
    lo, hi = float(np.min(X[:, feat])), float(np.max(X[:, feat]))
    if hi - lo < 1e-12:
        return ("leaf", n)
    thr = float(rng.uniform(lo, hi))
    left_mask = X[:, feat] < thr
    return ("node", feat, thr, _build_itree(X[left_mask], rng, depth + 1, max_depth), _build_itree(X[~left_mask], rng, depth + 1, max_depth))

def _path_len(node, x, depth=0):
    if node[0] == "leaf":
        return depth + _c_factor(node[1])
    _, feat, thr, left, right = node
    return _path_len(left if x[feat] < thr else right, x, depth + 1)

def score_iforest(X, rng, n_trees=60, sample_size=128):
    N = X.shape[0]
    ss = min(sample_size, N)
    max_depth = int(math.ceil(math.log2(max(ss, 2))))
    depths = np.zeros(N)
    for _ in range(n_trees):
        sub = X[rng.choice(N, size=ss, replace=False)]
        tree = _build_itree(sub, rng, 0, max_depth)
        for i in range(N):
            depths[i] += _path_len(tree, X[i], 0)
    avg_h = depths / n_trees
    return np.power(2.0, -avg_h / max(_c_factor(ss), 1e-9))

def run_scenario(seed, scenario):
    rng = np.random.default_rng(seed)
    if scenario == "multimodal_local_density":
        # Tight cluster at (-4, 0) sd=0.25 (140 pts) + wide cluster at (4, 0) sd=2.0 (140 pts)
        c1 = rng.normal([-4.0, 0.0], 0.25, (140, 2))
        c2 = rng.normal([4.0, 0.0], 2.0, (140, 2))
        # Local anomalies near tight cluster at radius ~1.4 (inside global scale!)
        ang = rng.uniform(0, 2 * math.pi, 20)
        rad = rng.uniform(1.1, 1.6, 20)
        anom = np.column_stack([-4.0 + rad * np.cos(ang), rad * np.sin(ang)])
        X = np.vstack([c1, c2, anom])
        y = np.array([0] * 280 + [1] * 20)
    else:
        # Correlated unimodal Gaussian (rho=0.95) with off-axis anomalies
        cov = np.array([[1.0, 0.95], [0.95, 1.0]])
        norm = rng.multivariate_normal([0.0, 0.0], cov, 280)
        # Anomalies along minor eigenvector (-1, 1)/sqrt(2) at small Euclidean norm ~1.2..1.8
        signs = rng.choice([-1.0, 1.0], 20)
        mag = rng.uniform(0.9, 1.5, 20)
        anom = np.column_stack([signs * mag, -signs * mag]) + rng.normal(0.0, 0.1, (20, 2))
        X = np.vstack([norm, anom])
        y = np.array([0] * 280 + [1] * 20)

    return {
        "Z-Score": auroc(y, score_zscore(X)),
        "Mahalanobis": auroc(y, score_mahalanobis(X)),
        "LOF": auroc(y, score_lof(X, k=15)),
        "Isolation-Forest": auroc(y, score_iforest(X, rng, n_trees=60)),
    }

def run_all():
    methods = ["Z-Score", "Mahalanobis", "LOF", "Isolation-Forest"]
    out = {"seeds": SEEDS, "scenarios": {}, "paired_tests": {}}
    raws = {}
    for sc in ("multimodal_local_density", "unimodal_correlated_gaussian"):
        raw = {m: [] for m in methods}
        for s in SEEDS:
            r = run_scenario(s, sc)
            for m in methods:
                raw[m].append(r[m])
        out["scenarios"][sc] = {
            m: {"mean": round(float(np.mean(raw[m])), 4), "sd": round(float(np.std(raw[m], ddof=1)), 4), "values": [round(x, 5) for x in raw[m]]}
            for m in methods
        }
        raws[sc] = raw

    a = raws["multimodal_local_density"]
    b = raws["unimodal_correlated_gaussian"]
    out["paired_tests"]["local_lof_vs_iforest"] = paired_t(a["LOF"], a["Isolation-Forest"])
    out["paired_tests"]["local_lof_vs_mahal"] = paired_t(a["LOF"], a["Mahalanobis"])
    out["paired_tests"]["gauss_mahal_vs_zscore"] = paired_t(b["Mahalanobis"], b["Z-Score"])
    out["paired_tests"]["gauss_mahal_vs_iforest"] = paired_t(b["Mahalanobis"], b["Isolation-Forest"])
    out["paired_tests"]["gauss_mahal_vs_lof"] = paired_t(b["Mahalanobis"], b["LOF"])

    c1 = out["paired_tests"]["local_lof_vs_iforest"]["significant"] and out["paired_tests"]["local_lof_vs_iforest"]["mean_diff"] > 0
    c2 = out["paired_tests"]["local_lof_vs_mahal"]["significant"] and out["paired_tests"]["local_lof_vs_mahal"]["mean_diff"] > 0
    c3 = out["paired_tests"]["gauss_mahal_vs_zscore"]["significant"] and out["paired_tests"]["gauss_mahal_vs_zscore"]["mean_diff"] > 0
    if c1 and c2 and c3:
        verdict = "有条件成立"
    elif c1 or c3:
        verdict = "部分成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=140)
    colors = ["#64748b", "#0ea5e9", "#10b981", "#f59e0b"]
    for ax, (sc, title) in zip(axes, [("multimodal_local_density", "Multimodal Varying-Density Local Outliers"), ("unimodal_correlated_gaussian", "Correlated Unimodal Off-Axis Outliers")]):
        means = [out["scenarios"][sc][m]["mean"] for m in methods]
        sds = [out["scenarios"][sc][m]["sd"] for m in methods]
        x = np.arange(len(methods))
        ax.bar(x, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        ax.set_ylim(0.0, 1.18)
        for xi, m, s in zip(x, means, sds):
            ax.text(xi, m + s + 0.025, f"{m:.3f}", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=12, ha="right", fontsize=8.8)
        ax.set_ylabel("AUROC [higher is better]")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    en_v = {"成立": "Supported", "部分成立": "Partially Supported", "有条件成立": "Conditionally Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"P13 Unsupervised Anomaly Detection (12 seeds) | Verdict: {en_v}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    return out

def self_test():
    r1 = run_scenario(3501, "multimodal_local_density")
    r2 = run_scenario(3501, "unimodal_correlated_gaussian")
    assert all(0.0 <= v <= 1.0 for v in r1.values())
    assert all(0.0 <= v <= 1.0 for v in r2.values())
    print("P13 --self-test: 2/2 PASSED")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        res = run_all()
        print("P13 Verdict:", res["verdict"])
        for sc, vals in res["scenarios"].items():
            print(" ", sc, {k: f"{v['mean']}±{v['sd']}" for k, v in vals.items()})
        print("  Tests:", res["paired_tests"])
