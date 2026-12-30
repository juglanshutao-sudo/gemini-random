#!/usr/bin/env python3
"""Exploratory R&D (P12): Unsupervised Source Separation (Random-Orth, PCA-SVD, FastICA, NMF-MU)."""
import argparse, itertools, json, math, os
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
    wins = int(np.sum(d > 0))  # higher correlation is better
    return {"mean_diff": round(mean_d, 5), "sd_diff": round(sd_d, 5), "t_stat": round(t_stat, 4), "wins": wins, "n": len(d), "significant": abs(t_stat) > T_CRIT}

def best_matched_corr(S_true, S_est):
    # S_true, S_est: (N, K)
    K = S_true.shape[1]
    C = np.zeros((K, K))
    for i in range(K):
        a = S_true[:, i] - np.mean(S_true[:, i])
        na = np.linalg.norm(a)
        for j in range(K):
            b = S_est[:, j] - np.mean(S_est[:, j])
            nb = np.linalg.norm(b)
            C[i, j] = abs(float(np.dot(a, b)) / (na * nb + 1e-12))
    best = 0.0
    for perm in itertools.permutations(range(K)):
        score = sum(C[i, perm[i]] for i in range(K)) / K
        if score > best:
            best = score
    return best

def pca_svd(X, K):
    Xc = X - np.mean(X, axis=0, keepdims=True)
    U, S, _ = np.linalg.svd(Xc, full_matrices=False)
    return U[:, :K] * S[:K]

def fast_ica(X, K, rng, max_iter=200):
    Xc = X - np.mean(X, axis=0, keepdims=True)
    cov = (Xc.T @ Xc) / Xc.shape[0]
    eigvals, eigvecs = np.linalg.eigh(cov)
    idx = np.argsort(eigvals)[::-1][:K]
    D_inv = np.diag(1.0 / np.sqrt(np.maximum(eigvals[idx], 1e-10)))
    Xw = Xc @ eigvecs[:, idx] @ D_inv
    W = np.linalg.qr(rng.normal(size=(K, K)))[0]
    for _ in range(max_iter):
        WX = Xw @ W.T
        g = np.tanh(WX)
        gp = 1.0 - g * g
        W_new = (g.T @ Xw) / Xw.shape[0] - np.diag(np.mean(gp, axis=0)) @ W
        # Symmetric decorrelation
        U, _, Vt = np.linalg.svd(W_new, full_matrices=False)
        W_new = U @ Vt
        if np.max(np.abs(np.abs(np.diag(W_new @ W.T)) - 1.0)) < 1e-6:
            W = W_new
            break
        W = W_new
    return Xw @ W.T

def nmf_mu(X, K, rng, max_iter=300):
    # Shift non-negative if needed
    Xp = np.maximum(X - np.min(X), 1e-6) if np.min(X) < 0 else np.maximum(X, 1e-6)
    N, D = Xp.shape
    W = rng.uniform(0.1, 1.0, (N, K))
    H = rng.uniform(0.1, 1.0, (K, D))
    for _ in range(max_iter):
        H *= (W.T @ Xp) / (W.T @ W @ H + 1e-10)
        W *= (Xp @ H.T) / (W @ H @ H.T + 1e-10)
    return W

def run_scenario(seed, scenario):
    rng = np.random.default_rng(seed)
    N, K = 600, 3
    if scenario == "signed_supergaussian_ica":
        t = np.linspace(0, 8 * math.pi, N)
        s1 = rng.laplace(0.0, 1.0, N)
        s2 = np.sin(t + rng.uniform(0, 2 * math.pi))
        s3 = np.sign(rng.normal(size=N)) * (np.abs(rng.normal(size=N)) ** 2.2)
        S = np.column_stack([s1, s2, s3])
        S = (S - np.mean(S, axis=0)) / (np.std(S, axis=0) + 1e-12)
        A = rng.normal(0.0, 1.0, (K, K))
        while abs(np.linalg.det(A)) < 0.4:
            A = rng.normal(0.0, 1.0, (K, K))
        X = S @ A.T + rng.normal(0.0, 0.03, (N, K))
    else:
        # Sparse non-negative parts-based mixture
        S = rng.exponential(1.0, (N, K)) * (rng.random((N, K)) < 0.35)
        A = rng.uniform(0.2, 1.2, (K, K))
        while abs(np.linalg.det(A)) < 0.15:
            A = rng.uniform(0.2, 1.2, (K, K))
        X = S @ A.T + rng.uniform(0.0, 0.02, (N, K))

    Q = np.linalg.qr(np.random.default_rng(seed * 100 + 1).normal(size=(K, K)))[0]
    res = {
        "Random-Orth": best_matched_corr(S, X @ Q),
        "PCA-SVD": best_matched_corr(S, pca_svd(X, K)),
        "FastICA": best_matched_corr(S, fast_ica(X, K, np.random.default_rng(seed * 100 + 2))),
        "NMF-MU": best_matched_corr(S, nmf_mu(X, K, np.random.default_rng(seed * 100 + 3))),
    }
    return res

def run_all():
    methods = ["Random-Orth", "PCA-SVD", "FastICA", "NMF-MU"]
    out = {"seeds": SEEDS, "scenarios": {}, "paired_tests": {}}
    raws = {}
    for sc in ("signed_supergaussian_ica", "nonnegative_parts_nmf"):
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

    a = raws["signed_supergaussian_ica"]
    b = raws["nonnegative_parts_nmf"]
    out["paired_tests"]["ica_fastica_vs_pca"] = paired_t(a["FastICA"], a["PCA-SVD"])
    out["paired_tests"]["ica_fastica_vs_nmf"] = paired_t(a["FastICA"], a["NMF-MU"])
    out["paired_tests"]["nmf_nmf_vs_pca"] = paired_t(b["NMF-MU"], b["PCA-SVD"])
    out["paired_tests"]["nmf_nmf_vs_fastica"] = paired_t(b["NMF-MU"], b["FastICA"])

    c1 = out["paired_tests"]["ica_fastica_vs_pca"]["significant"] and out["paired_tests"]["ica_fastica_vs_pca"]["mean_diff"] > 0
    c2 = out["paired_tests"]["ica_fastica_vs_nmf"]["significant"] and out["paired_tests"]["ica_fastica_vs_nmf"]["mean_diff"] > 0
    c3 = out["paired_tests"]["nmf_nmf_vs_pca"]["significant"] and out["paired_tests"]["nmf_nmf_vs_pca"]["mean_diff"] > 0
    c4 = out["paired_tests"]["nmf_nmf_vs_fastica"]["significant"] and out["paired_tests"]["nmf_nmf_vs_fastica"]["mean_diff"] > 0
    if c1 and c2 and c3 and c4:
        verdict = "成立"
    elif c1 and c2 and c3:
        verdict = "部分成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5), dpi=140)
    colors = ["#64748b", "#0ea5e9", "#f59e0b", "#10b981"]
    for ax, (sc, title) in zip(axes, [("signed_supergaussian_ica", "Signed Non-Gaussian Mixture (ICA)"), ("nonnegative_parts_nmf", "Sparse Non-Negative Mixture (NMF)")]):
        means = [out["scenarios"][sc][m]["mean"] for m in methods]
        sds = [out["scenarios"][sc][m]["sd"] for m in methods]
        x = np.arange(len(methods))
        ax.bar(x, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        ax.set_ylim(0.0, 1.18)
        for xi, m, s in zip(x, means, sds):
            ax.text(xi, m + s + 0.025, f"{m:.3f}", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(methods, fontsize=9)
        ax.set_ylabel("Matched |Pearson r| [higher is better]")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    en_v = {"成立": "Supported", "部分成立": "Partially Supported", "有条件成立": "Conditionally Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"P12 Unsupervised Source Separation (12 seeds) | Verdict: {en_v}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    return out

def self_test():
    r1 = run_scenario(3501, "signed_supergaussian_ica")
    r2 = run_scenario(3501, "nonnegative_parts_nmf")
    assert all(0.0 <= v <= 1.01 for v in r1.values())
    assert all(0.0 <= v <= 1.01 for v in r2.values())
    print("P12 --self-test: 2/2 PASSED")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        res = run_all()
        print("P12 Verdict:", res["verdict"])
        for sc, vals in res["scenarios"].items():
            print(" ", sc, {k: f"{v['mean']}±{v['sd']}" for k, v in vals.items()})
        print("  Tests:", res["paired_tests"])
