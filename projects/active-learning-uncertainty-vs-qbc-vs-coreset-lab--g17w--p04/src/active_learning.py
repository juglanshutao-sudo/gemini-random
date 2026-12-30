"""Pool-Based Active Learning: Random, Margin Uncertainty, Bagged QBC, and Greedy k-Center Coreset."""
from __future__ import annotations
from typing import List, Tuple
import numpy as np


def _fit_rbf_logistic(X: np.ndarray, y: np.ndarray, X_basis: np.ndarray, gamma: float = 0.5, reg: float = 0.1, steps: int = 80, lr: float = 0.4) -> np.ndarray:
    """Fast kernelized logistic classifier using RBF features over X_basis."""
    sq1 = np.sum(X * X, axis=1, keepdims=True)
    sq2 = np.sum(X_basis * X_basis, axis=1, keepdims=True).T
    K = np.exp(-gamma * np.maximum(0.0, sq1 + sq2 - 2.0 * (X @ X_basis.T)))
    Phi = np.hstack([K, np.ones((len(X), 1), dtype=np.float64)])
    w = np.zeros(Phi.shape[1], dtype=np.float64)
    n = len(X)
    for _ in range(steps):
        logits = np.clip(Phi @ w, -20.0, 20.0)
        p = 1.0 / (1.0 + np.exp(-logits))
        grad = (Phi.T @ (p - y)) / n + reg * w
        grad[-1] -= reg * w[-1]
        w -= lr * grad
    return w


def _predict_proba(X: np.ndarray, X_basis: np.ndarray, w: np.ndarray, gamma: float = 0.5) -> np.ndarray:
    sq1 = np.sum(X * X, axis=1, keepdims=True)
    sq2 = np.sum(X_basis * X_basis, axis=1, keepdims=True).T
    K = np.exp(-gamma * np.maximum(0.0, sq1 + sq2 - 2.0 * (X @ X_basis.T)))
    Phi = np.hstack([K, np.ones((len(X), 1), dtype=np.float64)])
    return 1.0 / (1.0 + np.exp(-np.clip(Phi @ w, -20.0, 20.0)))


def select_batch(
    strategy: str,
    X_pool: np.ndarray,
    y_pool: np.ndarray,
    labeled_idx: List[int],
    unlabeled_idx: List[int],
    X_basis: np.ndarray,
    batch_size: int,
    rng: np.random.Generator,
    gamma: float = 0.5,
) -> List[int]:
    """Select next batch of pool indices to label under the specified query strategy."""
    b = min(batch_size, len(unlabeled_idx))
    if b <= 0:
        return []
    if strategy == "Random":
        return rng.choice(unlabeled_idx, size=b, replace=False).tolist()

    X_l, y_l = X_pool[labeled_idx], y_pool[labeled_idx]
    X_u = X_pool[unlabeled_idx]

    if strategy == "Margin Uncertainty":
        w = _fit_rbf_logistic(X_l, y_l, X_basis, gamma=gamma)
        probs = _predict_proba(X_u, X_basis, w, gamma=gamma)
        # Smallest |p - 0.5| = highest uncertainty
        scores = np.abs(probs - 0.5)
        pick_local = np.argsort(scores)[:b]
        return [unlabeled_idx[int(i)] for i in pick_local]

    if strategy == "QBC (Committee)":
        n_comm = 5
        preds = np.zeros((n_comm, len(unlabeled_idx)), dtype=np.float64)
        for c in range(n_comm):
            boot = rng.choice(len(labeled_idx), size=len(labeled_idx), replace=True)
            w_c = _fit_rbf_logistic(X_l[boot], y_l[boot], X_basis, gamma=gamma, steps=60)
            preds[c] = _predict_proba(X_u, X_basis, w_c, gamma=gamma)
        # Vote variance across committee members
        disagreement = np.var(preds, axis=0)
        pick_local = np.argsort(-disagreement)[:b]
        return [unlabeled_idx[int(i)] for i in pick_local]

    if strategy == "Greedy k-Center Coreset":
        # Sener & Savarese (2018): greedily pick unlabeled point farthest from current labeled set
        chosen_local: List[int] = []
        centers = X_l.copy()
        rem_mask = np.ones(len(unlabeled_idx), dtype=bool)
        for _ in range(b):
            sq_u = np.sum(X_u * X_u, axis=1, keepdims=True)
            sq_c = np.sum(centers * centers, axis=1, keepdims=True).T
            d2 = np.maximum(0.0, sq_u + sq_c - 2.0 * (X_u @ centers.T))
            min_d2 = np.min(d2, axis=1)
            min_d2[~rem_mask] = -1.0
            best = int(np.argmax(min_d2))
            rem_mask[best] = False
            chosen_local.append(best)
            centers = np.vstack([centers, X_u[best:best + 1]])
        return [unlabeled_idx[i] for i in chosen_local]

    raise ValueError(f"Unknown strategy: {strategy}")


def generate_al_dataset(regime: str, n_pool: int = 400, n_test: int = 300, seed: int = 42):
    rng = np.random.default_rng(seed)
    n_tot = n_pool + n_test
    if regime == "concentric_rings":
        r_in = rng.normal(1.0, 0.22, n_tot // 2)
        r_out = rng.normal(2.4, 0.28, n_tot - n_tot // 2)
        th1 = rng.uniform(0, 2 * np.pi, len(r_in))
        th2 = rng.uniform(0, 2 * np.pi, len(r_out))
        X1 = np.column_stack([r_in * np.cos(th1), r_in * np.sin(th1)])
        X2 = np.column_stack([r_out * np.cos(th2), r_out * np.sin(th2)])
        X = np.vstack([X1, X2])
        y = np.concatenate([np.zeros(len(r_in)), np.ones(len(r_out))])
    elif regime == "rare_cluster_imbalanced":
        n_pos = int(0.15 * n_tot)
        n_neg = n_tot - n_pos
        X_neg = rng.normal([0.0, 0.0], 1.3, size=(n_neg, 2))
        X_pos = rng.normal([2.2, 2.0], 0.55, size=(n_pos, 2))
        X = np.vstack([X_neg, X_pos])
        y = np.concatenate([np.zeros(n_neg), np.ones(n_pos)])
    elif regime == "four_clusters_xor":
        q = n_tot // 4
        c0 = rng.normal([-1.5, -1.5], 0.55, size=(q, 2))
        c1 = rng.normal([1.5, 1.5], 0.55, size=(q, 2))
        c2 = rng.normal([-1.5, 1.5], 0.55, size=(q, 2))
        c3 = rng.normal([1.5, -1.5], 0.55, size=(n_tot - 3 * q, 2))
        X = np.vstack([c0, c1, c2, c3])
        y = np.concatenate([np.zeros(2 * q), np.ones(n_tot - 2 * q)])
    else:
        raise ValueError(regime)
    perm = rng.permutation(n_tot)
    X, y = X[perm], y[perm]
    return X[:n_pool], y[:n_pool], X[n_pool:], y[n_pool:]
