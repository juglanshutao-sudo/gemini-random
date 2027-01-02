"""Implicit-feedback Top-K recommenders: PureSVD, EASE^R, Implicit ALS, ItemKNN, BPR-SGD, Popularity."""
from __future__ import annotations

import numpy as np


def generate_implicit_data(n_users: int, n_items: int, rank: int, density: float, seed: int, pop_skew: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Generate synthetic latent-factor implicit interaction matrix split into train and leave-k-out test."""
    rng = np.random.default_rng(seed)
    U = rng.normal(0, 1.0 / np.sqrt(rank), size=(n_users, rank))
    V = rng.normal(0, 1.0 / np.sqrt(rank), size=(n_items, rank))
    logits = 2.5 * (U @ V.T)
    if pop_skew > 0.0:
        ranks = np.arange(1, n_items + 1, dtype=np.float64)
        bias = pop_skew * (np.log(1.0 / (ranks ** 0.7)) - np.mean(np.log(1.0 / (ranks ** 0.7))))
        logits = logits + bias[None, :]
    probs = 1.0 / (1.0 + np.exp(-logits))
    thresh = np.quantile(probs, 1.0 - density)
    R = (probs >= thresh).astype(np.float64)
    train = R.copy()
    test = np.zeros_like(R)
    for u in range(n_users):
        pos = np.where(R[u] > 0)[0]
        if len(pos) < 3:
            top = np.argsort(probs[u])[::-1][:4]
            R[u, top] = 1.0
            train[u, top] = 1.0
            pos = np.where(R[u] > 0)[0]
        n_hold = max(1, int(round(0.2 * len(pos))))
        held = rng.choice(pos, size=n_hold, replace=False)
        train[u, held] = 0.0
        test[u, held] = 1.0
    return train, test


def fit_puresvd(R: np.ndarray, rank: int = 12) -> np.ndarray:
    U, s, Vt = np.linalg.svd(R, full_matrices=False)
    k = min(rank, len(s))
    return (U[:, :k] * s[:k]) @ Vt[:k, :]


def fit_ease_r(R: np.ndarray, l2: float = 25.0) -> np.ndarray:
    """Steck (WWW 2019) Embarrassingly Shallow Autoencoder (EASE^R) closed-form linear model."""
    G = R.T @ R
    diag_idx = np.arange(G.shape[0])
    G[diag_idx, diag_idx] += l2
    P = np.linalg.inv(G)
    diag_p = np.diag(P)
    B = P / (-diag_p[None, :])
    B[diag_idx, diag_idx] = 0.0
    return R @ B


def fit_implicit_als(R: np.ndarray, rank: int = 12, alpha: float = 15.0, reg: float = 0.5, iters: int = 12, seed: int = 0) -> np.ndarray:
    """Hu-Koren-Volinsky (2008) Weighted Alternating Least Squares for implicit feedback."""
    rng = np.random.default_rng(seed)
    n_u, n_i = R.shape
    X = rng.normal(0, 0.1, size=(n_u, rank))
    Y = rng.normal(0, 0.1, size=(n_i, rank))
    I = np.eye(rank) * reg
    P = (R > 0).astype(np.float64)
    C_minus_1 = alpha * R
    for _ in range(iters):
        YtY = Y.T @ Y + I
        for u in range(n_u):
            pos = np.where(P[u] > 0)[0]
            if len(pos) == 0:
                X[u] = 0.0
                continue
            Yp = Y[pos]
            w = C_minus_1[u, pos]
            A = YtY + (Yp.T * w) @ Yp
            b = (Yp.T * (1.0 + w)) @ np.ones(len(pos))
            X[u] = np.linalg.solve(A, b)
        XtX = X.T @ X + I
        for i in range(n_i):
            pos = np.where(P[:, i] > 0)[0]
            if len(pos) == 0:
                Y[i] = 0.0
                continue
            Xp = X[pos]
            w = C_minus_1[pos, i]
            A = XtX + (Xp.T * w) @ Xp
            b = (Xp.T * (1.0 + w)) @ np.ones(len(pos))
            Y[i] = np.linalg.solve(A, b)
    return X @ Y.T


def fit_item_knn(R: np.ndarray, k: int = 20) -> np.ndarray:
    """Item-based cosine collaborative filtering with non-negative similarity and top-k truncation."""
    norms = np.linalg.norm(R, axis=0, keepdims=True)
    safe_norms = np.where(norms > 0, norms, 1.0)
    Rn = R / safe_norms
    sim = Rn.T @ Rn
    np.fill_diagonal(sim, 0.0)
    sim = np.maximum(sim, 0.0)
    n_items = sim.shape[0]
    k_eff = max(0, min(k, n_items - 1))
    if k_eff == 0:
        return np.zeros_like(R, dtype=np.float64)
    if k_eff < n_items:
        idx = np.argpartition(sim, -k_eff, axis=1)[:, :-k_eff]
        rows = np.arange(n_items)[:, None]
        sim[rows, idx] = 0.0
    return R @ sim


def fit_bpr_sgd(R: np.ndarray, rank: int = 12, lr: float = 0.05, reg: float = 0.01, epochs: int = 25, seed: int = 0) -> np.ndarray:
    """Rendle et al. (2009) Bayesian Personalized Ranking via pairwise SGD with precomputed negative pools."""
    rng = np.random.default_rng(seed)
    n_u, n_i = R.shape
    U = rng.normal(0, 0.1, size=(n_u, rank))
    V = rng.normal(0, 0.1, size=(n_i, rank))
    user_pos = [np.where(R[u] > 0)[0] for u in range(n_u)]
    user_neg = [np.where(R[u] <= 0)[0] for u in range(n_u)]
    valid_u = np.array([u for u in range(n_u) if len(user_pos[u]) > 0 and len(user_neg[u]) > 0], dtype=np.int64)
    if len(valid_u) == 0:
        return np.zeros((n_u, n_i), dtype=np.float64)
    n_pairs = int(np.sum(R > 0))
    for _ in range(epochs):
        us = rng.choice(valid_u, size=n_pairs)
        for u in us:
            pos_items = user_pos[u]
            neg_items = user_neg[u]
            i = int(pos_items[rng.integers(len(pos_items))])
            j = int(neg_items[rng.integers(len(neg_items))])
            x_uij = float(np.dot(U[u], V[i] - V[j]))
            sig = 1.0 / (1.0 + np.exp(np.clip(x_uij, -30.0, 30.0)))
            u_vec = U[u].copy()
            U[u] += lr * (sig * (V[i] - V[j]) - reg * u_vec)
            V[i] += lr * (sig * u_vec - reg * V[i])
            V[j] += lr * (-sig * u_vec - reg * V[j])
    return U @ V.T


def fit_popularity(R: np.ndarray) -> np.ndarray:
    pop = np.sum(R, axis=0, keepdims=True)
    return np.repeat(pop, R.shape[0], axis=0)


def eval_topk(scores: np.ndarray, train: np.ndarray, test: np.ndarray, k: int = 10) -> dict:
    n_items = scores.shape[1]
    k_eff = max(1, min(k, n_items))
    masked = np.array(scores, dtype=np.float64, copy=True)
    masked[train > 0] = -np.inf
    topk = np.argsort(masked, axis=1)[:, ::-1][:, :k_eff]
    discounts = 1.0 / np.log2(np.arange(2, k_eff + 2))
    ndcgs, recalls = [], []
    rec_counts = np.zeros(n_items, dtype=np.float64)
    for u in range(scores.shape[0]):
        gt = np.where(test[u] > 0)[0]
        if len(gt) == 0:
            continue
        hits = np.isin(topk[u], gt).astype(np.float64)
        dcg = float(np.sum(hits * discounts))
        idcg = float(np.sum(discounts[:min(len(gt), k_eff)]))
        ndcgs.append(dcg / max(idcg, 1e-12))
        recalls.append(float(np.sum(hits)) / len(gt))
        rec_counts[topk[u]] += 1.0
    if not ndcgs:
        return {"ndcg10": 0.0, "recall10": 0.0, "coverage": 0.0}
    coverage = float(np.sum(rec_counts > 0) / n_items)
    return {
        "ndcg10": float(np.mean(ndcgs)),
        "recall10": float(np.mean(recalls)),
        "coverage": coverage,
    }
