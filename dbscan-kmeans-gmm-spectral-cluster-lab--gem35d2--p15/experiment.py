#!/usr/bin/env python3
"""Exploratory R&D (P15): Unsupervised Clustering (K-Means++, GMM-EM, DBSCAN, Spectral-RBF)."""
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

def adjusted_rand_index(y_true, y_pred):
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    u_t, inv_t = np.unique(y_true, return_inverse=True)
    u_p, inv_p = np.unique(y_pred, return_inverse=True)
    cont = np.zeros((len(u_t), len(u_p)), dtype=np.int64)
    np.add.at(cont, (inv_t, inv_p), 1)
    def comb2(arr):
        return arr * (arr - 1) // 2
    sum_comb_c = int(np.sum(comb2(cont)))
    sum_comb_a = int(np.sum(comb2(np.sum(cont, axis=1))))
    sum_comb_b = int(np.sum(comb2(np.sum(cont, axis=0))))
    total = int(comb2(len(y_true)))
    if total == 0:
        return 1.0
    expected = (sum_comb_a * sum_comb_b) / total
    max_idx = 0.5 * (sum_comb_a + sum_comb_b)
    denom = max_idx - expected
    return float((sum_comb_c - expected) / denom) if abs(denom) > 1e-12 else 0.0

def kmeans_pp(X, k, rng, iters=50):
    N = X.shape[0]
    centers = [X[int(rng.integers(0, N))]]
    for _ in range(1, k):
        d2 = np.min([np.sum((X - c)**2, axis=1) for c in centers], axis=0)
        probs = d2 / (np.sum(d2) + 1e-12)
        centers.append(X[int(rng.choice(N, p=probs))])
    C = np.array(centers)
    labels = np.zeros(N, dtype=int)
    for _ in range(iters):
        dist = np.sum((X[:, None, :] - C[None, :, :])**2, axis=2)
        new_labels = np.argmin(dist, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            pts = X[labels == j]
            if len(pts) > 0:
                C[j] = np.mean(pts, axis=0)
    return labels

def gmm_em(X, k, rng, iters=60):
    N, D = X.shape
    init_lbl = kmeans_pp(X, k, rng, iters=15)
    means = np.array([np.mean(X[init_lbl == j], axis=0) if np.any(init_lbl == j) else X[rng.integers(0, N)] for j in range(k)])
    covs = np.array([np.eye(D) * 0.5 for _ in range(k)])
    weights = np.full(k, 1.0 / k)
    for _ in range(iters):
        resp = np.zeros((N, k))
        log_resp = np.zeros((N, k))
        for j in range(k):
            cov = covs[j] + 1e-5 * np.eye(D)
            inv = np.linalg.inv(cov)
            sign, logdet = np.linalg.slogdet(cov)
            diff = X - means[j]
            maha = np.sum((diff @ inv) * diff, axis=1)
            log_resp[:, j] = math.log(max(float(weights[j]), 1e-12)) - 0.5 * (D * math.log(2 * math.pi) + logdet + maha)
        m_log = np.max(log_resp, axis=1, keepdims=True)
        resp = np.exp(log_resp - m_log)
        resp /= (np.sum(resp, axis=1, keepdims=True) + 1e-15)
        nk = np.sum(resp, axis=0) + 1e-9
        weights = nk / N
        for j in range(k):
            means[j] = (resp[:, j] @ X) / nk[j]
            diff = X - means[j]
            covs[j] = ((diff.T * resp[:, j]) @ diff) / nk[j] + 1e-5 * np.eye(D)
    return np.argmax(resp, axis=1)

def dbscan(X, eps=0.28, min_pts=5):
    N = X.shape[0]
    dist = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2)
    labels = np.full(N, -1, dtype=int)
    cid = 0
    for i in range(N):
        if labels[i] != -1:
            continue
        nbrs = list(np.where(dist[i] <= eps)[0])
        if len(nbrs) < min_pts:
            continue
        labels[i] = cid
        q = list(nbrs)
        idx = 0
        while idx < len(q):
            p = q[idx]; idx += 1
            if labels[p] == -1:
                labels[p] = cid
                pnbrs = list(np.where(dist[p] <= eps)[0])
                if len(pnbrs) >= min_pts:
                    q.extend(pnbrs)
        cid += 1
    return labels

def spectral_rbf(X, k, rng, gamma=12.0):
    sq = np.sum((X[:, None, :] - X[None, :, :])**2, axis=2)
    W = np.exp(-gamma * sq)
    np.fill_diagonal(W, 0.0)
    deg = np.sum(W, axis=1)
    d_inv_sqrt = np.diag(1.0 / np.sqrt(np.maximum(deg, 1e-12)))
    L_sym = np.eye(X.shape[0]) - d_inv_sqrt @ W @ d_inv_sqrt
    _, eigvecs = np.linalg.eigh(L_sym)
    U = eigvecs[:, :k]
    U = U / (np.linalg.norm(U, axis=1, keepdims=True) + 1e-12)
    return kmeans_pp(U, k, rng, iters=50)

def run_scenario(seed, scenario):
    rng = np.random.default_rng(seed)
    n_half = 120
    if scenario == "nonconvex_moons":
        t1 = np.linspace(0, math.pi, n_half)
        t2 = np.linspace(0, math.pi, n_half)
        x1 = np.column_stack([np.cos(t1), np.sin(t1)]) + rng.normal(0.0, 0.075, (n_half, 2))
        x2 = np.column_stack([1.0 - np.cos(t2), 0.5 - np.sin(t2)]) + rng.normal(0.0, 0.075, (n_half, 2))
        X = np.vstack([x1, x2])
        y = np.array([0] * n_half + [1] * n_half)
        eps_db, gamma_sp = 0.25, 14.0
    else:
        # Anisotropic parallel elongated Gaussian blobs
        cov = np.array([[1.6, 1.35], [1.35, 1.25]])
        x1 = rng.multivariate_normal([0.0, 0.0], cov, n_half)
        x2 = rng.multivariate_normal([1.3, -0.9], cov, n_half)
        X = np.vstack([x1, x2])
        y = np.array([0] * n_half + [1] * n_half)
        eps_db, gamma_sp = 0.55, 1.5

    return {
        "K-Means++": adjusted_rand_index(y, kmeans_pp(X, 2, rng)),
        "GMM-EM": adjusted_rand_index(y, gmm_em(X, 2, rng)),
        "DBSCAN": adjusted_rand_index(y, dbscan(X, eps=eps_db, min_pts=5)),
        "Spectral-RBF": adjusted_rand_index(y, spectral_rbf(X, 2, rng, gamma=gamma_sp)),
    }

def run_all():
    methods = ["K-Means++", "GMM-EM", "DBSCAN", "Spectral-RBF"]
    out = {"seeds": SEEDS, "scenarios": {}, "paired_tests": {}}
    raws = {}
    for sc in ("nonconvex_moons", "anisotropic_gaussian_blobs"):
        raw = {m: [] for m in methods}
        for s in SEEDS:
            r = run_scenario(s, sc)
            for m in methods:
                raw[m].append(r[m])
        out["scenarios"][sc] = {
            m: {
                "mean": round(float(np.mean(raw[m])), 4),
                "sd": round(float(np.std(raw[m], ddof=1)), 4),
                "median": round(float(np.median(raw[m])), 4),
                "iqr": round(float(np.percentile(raw[m], 75) - np.percentile(raw[m], 25)), 4),
                "values": [round(x, 5) for x in raw[m]],
            }
            for m in methods
        }
        raws[sc] = raw

    a = raws["nonconvex_moons"]
    b = raws["anisotropic_gaussian_blobs"]
    out["paired_tests"]["moons_spectral_vs_kmeans"] = paired_t(a["Spectral-RBF"], a["K-Means++"])
    out["paired_tests"]["moons_dbscan_vs_kmeans"] = paired_t(a["DBSCAN"], a["K-Means++"])
    out["paired_tests"]["blobs_gmm_vs_kmeans"] = paired_t(b["GMM-EM"], b["K-Means++"])
    out["paired_tests"]["moons_spectral_vs_dbscan"] = paired_t(a["Spectral-RBF"], a["DBSCAN"])
    out["paired_tests"]["blobs_gmm_vs_dbscan"] = paired_t(b["GMM-EM"], b["DBSCAN"])
    out["paired_tests"]["blobs_gmm_vs_spectral"] = paired_t(b["GMM-EM"], b["Spectral-RBF"])

    c1 = out["paired_tests"]["moons_spectral_vs_kmeans"]["significant"] and out["paired_tests"]["moons_spectral_vs_kmeans"]["mean_diff"] > 0
    c2 = out["paired_tests"]["moons_dbscan_vs_kmeans"]["significant"] and out["paired_tests"]["moons_dbscan_vs_kmeans"]["mean_diff"] > 0
    c3 = out["paired_tests"]["blobs_gmm_vs_kmeans"]["significant"] and out["paired_tests"]["blobs_gmm_vs_kmeans"]["mean_diff"] > 0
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
    colors = ["#64748b", "#0ea5e9", "#10b981", "#8b5cf6"]
    for ax, (sc, title) in zip(axes, [("nonconvex_moons", "Non-Convex Two-Moons Manifold"), ("anisotropic_gaussian_blobs", "Anisotropic Elongated Gaussian Blobs")]):
        means = [out["scenarios"][sc][m]["mean"] for m in methods]
        sds = [out["scenarios"][sc][m]["sd"] for m in methods]
        x = np.arange(len(methods))
        ax.bar(x, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        lo_y = min(min(m - s for m, s in zip(means, sds)) - 0.08, -0.05)
        hi_y = max(max(m + s for m, s in zip(means, sds)) + 0.18, 1.15)
        ax.set_ylim(lo_y, hi_y)
        for xi, m, s in zip(x, means, sds):
            ax.text(xi, m + s + 0.03, f"{m:.3f}", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(methods, fontsize=9)
        ax.set_ylabel("Adjusted Rand Index (ARI) [higher is better]")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    en_v = {"成立": "Supported", "部分成立": "Partially Supported", "有条件成立": "Conditionally Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"P15 Unsupervised Clustering Benchmarks (12 seeds) | Verdict: {en_v}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    return out

def self_test():
    r1 = run_scenario(3501, "nonconvex_moons")
    r2 = run_scenario(3501, "anisotropic_gaussian_blobs")
    assert all(-1.0 <= v <= 1.01 for v in r1.values())
    assert all(-1.0 <= v <= 1.01 for v in r2.values())
    print("P15 --self-test: 2/2 PASSED")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        res = run_all()
        print("P15 Verdict:", res["verdict"])
        for sc, vals in res["scenarios"].items():
            print(" ", sc, {k: f"{v['mean']}±{v['sd']}" for k, v in vals.items()})
        print("  Tests:", res["paired_tests"])
