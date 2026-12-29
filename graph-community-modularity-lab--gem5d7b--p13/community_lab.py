#!/usr/bin/env python3
"""
P13 Exploratory R&D: Graph Community Detection & Modularity Resolution Limit Lab.

Refutable Hypotheses:
- H1 (SBM Detectability & Mixing Robustness): On 4-community Stochastic Block Models (N=120, k=4)
  across mixing parameter mu in [0.05..0.45] (10 seeds), Spectral Clustering and Greedy Modularity
  outperform Label Propagation (LPA) by >= +0.15 NMI in the high-mixing regime (mu=0.35).
  Failure criterion: Neither Spectral nor Greedy Modularity beats LPA by >= 0.15 NMI at mu=0.35.
- H2 (Fortunato–Barthélemy Resolution Limit): On a Ring of 24 cliques (each K_4, total N=96, 168 edges),
  standard Modularity Maximization (gamma=1.0) systematically merges adjacent cliques (detected communities
  <= 14 instead of 24, NMI < 0.90), whereas raising resolution gamma=3.5 recovers all 24 cliques (NMI >= 0.98).
  Failure criterion: gamma=1.0 detects > 14 communities or gamma=3.5 fails to reach NMI >= 0.98.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def nmi_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    n = len(y_true)
    _, t_idx = np.unique(y_true, return_inverse=True)
    _, p_idx = np.unique(y_pred, return_inverse=True)
    nt, np_ = int(t_idx.max()) + 1, int(p_idx.max()) + 1
    cm = np.zeros((nt, np_), dtype=float)
    for a, b in zip(t_idx, p_idx):
        cm[a, b] += 1.0
    pt = cm.sum(axis=1) / n
    pp = cm.sum(axis=0) / n
    ht = -float(np.sum(pt[pt > 0] * np.log(pt[pt > 0])))
    hp = -float(np.sum(pp[pp > 0] * np.log(pp[pp > 0])))
    if ht + hp == 0:
        return 1.0
    mi = 0.0
    for i in range(nt):
        for j in range(np_):
            if cm[i, j] > 0:
                pij = cm[i, j] / n
                mi += pij * math.log(pij / (pt[i] * pp[j]))
    return float(2.0 * mi / (ht + hp))


def make_sbm(n_per: int, k: int, mu: float, avg_deg: float, seed: int):
    rng = np.random.default_rng(seed)
    n = n_per * k
    labels = np.repeat(np.arange(k), n_per)
    p_in = min(0.95, avg_deg * (1.0 - mu) / max(1, n_per - 1))
    p_out = min(0.95, avg_deg * mu / max(1, n - n_per))
    A = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(i + 1, n):
            p = p_in if labels[i] == labels[j] else p_out
            if rng.random() < p:
                A[i, j] = A[j, i] = 1.0
    return A, labels


def make_ring_of_cliques(num_cliques: int = 24, clique_size: int = 4):
    n = num_cliques * clique_size
    A = np.zeros((n, n), dtype=float)
    labels = np.repeat(np.arange(num_cliques), clique_size)
    for c in range(num_cliques):
        base = c * clique_size
        for i in range(clique_size):
            for j in range(i + 1, clique_size):
                A[base + i, base + j] = A[base + j, base + i] = 1.0
        # Bridge edge to next clique
        nxt = ((c + 1) % num_cliques) * clique_size
        A[base + clique_size - 1, nxt] = A[nxt, base + clique_size - 1] = 1.0
    return A, labels


def label_propagation(A: np.ndarray, seed: int = 0, max_iter: int = 40) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    labels = np.arange(n)
    order = np.arange(n)
    for _ in range(max_iter):
        rng.shuffle(order)
        changed = False
        for u in order:
            nbrs = np.where(A[u] > 0)[0]
            if len(nbrs) == 0:
                continue
            vals, cnts = np.unique(labels[nbrs], return_counts=True)
            best = vals[cnts == cnts.max()]
            new_l = int(rng.choice(best))
            if new_l != labels[u]:
                labels[u] = new_l
                changed = True
        if not changed:
            break
    return labels


def louvain_greedy(A: np.ndarray, gamma: float = 1.0, seed: int = 0) -> np.ndarray:
    """Two-phase Louvain-style modularity maximization with resolution parameter gamma."""
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    m2 = float(A.sum())
    if m2 == 0:
        return np.arange(n)
    deg = A.sum(axis=1)
    comm = np.arange(n)

    def phase1(adj, degs, cur_comm):
        nn = len(degs)
        tot = np.zeros(nn)
        for i in range(nn):
            tot[cur_comm[i]] += degs[i]
        improved = True
        order = np.arange(nn)
        while improved:
            improved = False
            rng.shuffle(order)
            for u in order:
                c_old = cur_comm[u]
                k_u = degs[u]
                nbrs = np.where(adj[u] > 0)[0]
                if len(nbrs) == 0:
                    continue
                tot[c_old] -= k_u
                weights = {}
                for v in nbrs:
                    if v == u:
                        continue
                    cv = cur_comm[v]
                    weights[cv] = weights.get(cv, 0.0) + adj[u, v]
                best_c = c_old
                best_gain = weights.get(c_old, 0.0) - gamma * (tot[c_old] * k_u) / m2
                for c_cand, w_in in weights.items():
                    gain = w_in - gamma * (tot[c_cand] * k_u) / m2
                    if gain > best_gain + 1e-12:
                        best_gain = gain
                        best_c = c_cand
                cur_comm[u] = best_c
                tot[best_c] += k_u
                if best_c != c_old:
                    improved = True
        return cur_comm

    # Phase 1 + Phase 2 aggregation loop
    cur_A = A.copy()
    cur_deg = deg.copy()
    mapping = np.arange(n)
    for _ in range(6):
        local = phase1(cur_A, cur_deg, np.arange(cur_A.shape[0]))
        uniq, inv = np.unique(local, return_inverse=True)
        if len(uniq) == cur_A.shape[0]:
            break
        mapping = inv[mapping]
        k_new = len(uniq)
        new_A = np.zeros((k_new, k_new), dtype=float)
        for i in range(cur_A.shape[0]):
            ci = inv[i]
            for j in range(cur_A.shape[0]):
                if cur_A[i, j] > 0:
                    new_A[ci, inv[j]] += cur_A[i, j]
        cur_A = new_A
        cur_deg = cur_A.sum(axis=1)
    return mapping


def spectral_clustering(A: np.ndarray, k: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    deg = A.sum(axis=1)
    inv_sqrt = np.where(deg > 0, 1.0 / np.sqrt(np.maximum(deg, 1e-12)), 0.0)
    L_sym = np.eye(len(deg)) - (inv_sqrt[:, None] * A * inv_sqrt[None, :])
    vals, vecs = np.linalg.eigh(L_sym)
    U = vecs[:, :k]
    norms = np.linalg.norm(U, axis=1, keepdims=True)
    U = U / np.maximum(norms, 1e-12)
    # K-means++ on spectral embedding
    best_labels, best_inertia = None, float("inf")
    for _ in range(5):
        centers = [U[int(rng.integers(0, len(U)))]]
        for _ in range(1, k):
            d2 = np.min(np.sum((U[:, None, :] - np.array(centers)[None, :, :]) ** 2, axis=2), axis=1)
            probs = d2 / max(float(d2.sum()), 1e-12)
            centers.append(U[int(rng.choice(len(U), p=probs))])
        centers = np.array(centers)
        for _ in range(25):
            dists = np.sum((U[:, None, :] - centers[None, :, :]) ** 2, axis=2)
            lbl = np.argmin(dists, axis=1)
            new_c = np.array([U[lbl == j].mean(axis=0) if np.any(lbl == j) else centers[j] for j in range(k)])
            if np.allclose(new_c, centers):
                break
            centers = new_c
        inertia = float(np.sum(np.min(np.sum((U[:, None, :] - centers[None, :, :]) ** 2, axis=2), axis=1)))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = lbl
    return best_labels


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=10)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        A, y = make_sbm(15, 4, 0.1, 10.0, seed=1)
        assert nmi_score(y, spectral_clustering(A, 4, seed=1)) > 0.8
        assert nmi_score(y, louvain_greedy(A, 1.0, seed=1)) > 0.8
        print("community_lab self-test: PASS")
        return 0

    mus = [0.05, 0.15, 0.25, 0.35, 0.45]
    sbm_res = {m: {str(mu): [] for mu in mus} for m in ("LPA", "Louvain_g1", "Spectral")}
    for s in range(args.seeds):
        for mu in mus:
            A, y = make_sbm(30, 4, mu, avg_deg=12.0, seed=300 + s * 10 + int(mu * 100))
            sbm_res["LPA"][str(mu)].append(nmi_score(y, label_propagation(A, seed=s)))
            sbm_res["Louvain_g1"][str(mu)].append(nmi_score(y, louvain_greedy(A, gamma=1.0, seed=s)))
            sbm_res["Spectral"][str(mu)].append(nmi_score(y, spectral_clustering(A, 4, seed=s)))

    sbm_mean = {m: {k: round(float(np.mean(v)), 4) for k, v in d.items()} for m, d in sbm_res.items()}

    # Resolution limit on Ring of 24 cliques (K_4)
    A_ring, y_ring = make_ring_of_cliques(24, 4)
    gammas = [0.5, 1.0, 2.0, 3.5, 5.0]
    ring_res = {}
    for g in gammas:
        nmis, k_found = [], []
        for s in range(args.seeds):
            pred = louvain_greedy(A_ring, gamma=g, seed=50 + s)
            nmis.append(nmi_score(y_ring, pred))
            k_found.append(len(np.unique(pred)))
        ring_res[str(g)] = {
            "mean_communities": round(float(np.mean(k_found)), 2),
            "mean_nmi": round(float(np.mean(nmis)), 4),
        }

    results = {
        "seeds": args.seeds,
        "sbm_nmi_by_mu": sbm_mean,
        "ring_of_24_K4_cliques_resolution_limit": ring_res,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)
    for m, col in [("LPA", "#e67e22"), ("Louvain_g1", "#2980b9"), ("Spectral", "#27ae60")]:
        axes[0].plot(mus, [sbm_mean[m][str(mu)] for mu in mus], marker="o", label=m, color=col, linewidth=2)
    axes[0].set_title("4-Community SBM (N=120) — NMI vs Mixing μ")
    axes[0].set_xlabel("Mixing Parameter μ")
    axes[0].set_ylabel("Normalized Mutual Information (NMI)")
    axes[0].set_ylim(-0.02, 1.05)
    axes[0].grid(alpha=0.25)
    axes[0].legend()

    g_vals = [float(g) for g in gammas]
    ax_c = axes[1]
    ax_c.plot(g_vals, [ring_res[str(g)]["mean_communities"] for g in gammas], marker="s", color="#2980b9", linewidth=2, label="Detected Communities")
    ax_c.axhline(24, color="#27ae60", linestyle="--", label="True Cliques (24)")
    ax_c.set_xlabel("Resolution Parameter γ")
    ax_c.set_ylabel("Detected Communities", color="#2980b9")
    ax_c.set_title("Resolution Limit: Ring of 24 K₄ Cliques")
    ax_c.grid(alpha=0.25)
    ax_n = ax_c.twinx()
    ax_n.plot(g_vals, [ring_res[str(g)]["mean_nmi"] for g in gammas], marker="^", color="#c0392b", linewidth=2, linestyle=":", label="NMI")
    ax_n.set_ylabel("NMI", color="#c0392b")
    ax_n.set_ylim(0.5, 1.05)
    lines1, labels1 = ax_c.get_legend_handles_labels()
    lines2, labels2 = ax_n.get_legend_handles_labels()
    ax_c.legend(lines1 + lines2, labels1 + labels2, loc="lower right", fontsize=8)

    fig.suptitle(f"P13 Graph Community Detection & Resolution Limit ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
