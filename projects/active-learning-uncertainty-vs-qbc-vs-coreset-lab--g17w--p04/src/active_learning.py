"""Pool-Based Active Learning: Random, Margin Uncertainty, Stratified QBC, Incremental k-Center Coreset."""
from __future__ import annotations

from typing import List, Tuple
import numpy as np


def _fit_rbf_logistic(
    X_l: np.ndarray,
    y_l: np.ndarray,
    centers: np.ndarray,
    gamma: float = 0.5,
    reg: float = 0.1,
    lr: float = 0.4,
    steps: int = 80,
) -> np.ndarray:
    if not (np.isfinite(gamma) and gamma > 0.0):
        raise ValueError("gamma must be finite and > 0")
    d2 = np.sum((X_l[:, None, :] - centers[None, :, :]) ** 2, axis=2)
    Phi = np.hstack([np.exp(-gamma * d2), np.ones((len(X_l), 1))])
    w = np.zeros(Phi.shape[1], dtype=np.float64)
    for _ in range(steps):
        z = np.clip(Phi @ w, -20.0, 20.0)
        p = 1.0 / (1.0 + np.exp(-z))
        grad = (Phi.T @ (p - y_l)) / max(len(y_l), 1) + reg * w
        grad[-1] -= reg * w[-1]
        w -= lr * grad
        if float(np.linalg.norm(grad)) < 1e-6:
            break
    return w


def predict_proba_rbf(X: np.ndarray, centers: np.ndarray, w: np.ndarray, gamma: float = 0.5) -> np.ndarray:
    d2 = np.sum((X[:, None, :] - centers[None, :, :]) ** 2, axis=2)
    Phi = np.hstack([np.exp(-gamma * d2), np.ones((len(X), 1))])
    return 1.0 / (1.0 + np.exp(-np.clip(Phi @ w, -20.0, 20.0)))


def balanced_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    pos = y_true == 1
    neg = y_true == 0
    tpr = float(np.mean(y_pred[pos] == 1)) if np.any(pos) else 0.0
    tnr = float(np.mean(y_pred[neg] == 0)) if np.any(neg) else 0.0
    return 0.5 * (tpr + tnr)


def _stratified_bootstrap(y_l: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Draw bootstrap indices guaranteeing at least one sample from each present class."""
    n = len(y_l)
    classes = np.unique(y_l)
    if len(classes) < 2:
        return rng.integers(0, n, size=n)
    idx_list = []
    for c in classes:
        c_idx = np.where(y_l == c)[0]
        idx_list.append(int(rng.choice(c_idx)))
    rest = rng.integers(0, n, size=max(0, n - len(idx_list)))
    return np.concatenate([np.array(idx_list, dtype=int), rest])


def select_batch(
    strategy: str,
    X_pool: np.ndarray,
    labeled_idx: List[int],
    y_labeled: np.ndarray,
    unlabeled_idx: List[int],
    centers: np.ndarray,
    batch_size: int,
    seed: int = 0,
    gamma: float = 0.5,
) -> List[int]:
    if batch_size < 0:
        raise ValueError("batch_size must be >= 0")
    if batch_size == 0 or not unlabeled_idx:
        return []
    rng = np.random.default_rng(seed)
    b = min(batch_size, len(unlabeled_idx))

    if strategy == "Random":
        chosen = rng.choice(len(unlabeled_idx), size=b, replace=False)
        return [unlabeled_idx[int(i)] for i in chosen]

    if len(labeled_idx) == 0:
        chosen = rng.choice(len(unlabeled_idx), size=b, replace=False)
        return [unlabeled_idx[int(i)] for i in chosen]

    X_l = X_pool[labeled_idx]
    X_u = X_pool[unlabeled_idx]

    if strategy == "Margin Uncertainty":
        if len(np.unique(y_labeled)) < 2:
            chosen = rng.choice(len(unlabeled_idx), size=b, replace=False)
            return [unlabeled_idx[int(i)] for i in chosen]
        w = _fit_rbf_logistic(X_l, y_labeled, centers, gamma=gamma, steps=80)
        p = predict_proba_rbf(X_u, centers, w, gamma=gamma)
        # Random tie-breaking jitter prevents index-order bias under saturation
        scores = np.abs(p - 0.5) + rng.uniform(0.0, 1e-12, size=len(p))
        top = np.argsort(scores)[:b]
        return [unlabeled_idx[int(i)] for i in top]

    if strategy == "QBC (Committee)":
        if len(np.unique(y_labeled)) < 2:
            chosen = rng.choice(len(unlabeled_idx), size=b, replace=False)
            return [unlabeled_idx[int(i)] for i in chosen]
        preds = []
        for _ in range(5):
            boot = _stratified_bootstrap(y_labeled, rng)
            w = _fit_rbf_logistic(X_l[boot], y_labeled[boot], centers, gamma=gamma, steps=80)
            preds.append(predict_proba_rbf(X_u, centers, w, gamma=gamma))
        disagreement = np.var(np.vstack(preds), axis=0) + rng.uniform(0.0, 1e-12, size=len(unlabeled_idx))
        top = np.argsort(-disagreement)[:b]
        return [unlabeled_idx[int(i)] for i in top]

    if strategy == "Greedy k-Center Coreset":
        # Incremental O(b * |U|) min_d2 cache instead of O(b * |U| * (|L|+b)) recompute
        min_d2 = np.min(np.sum((X_u[:, None, :] - X_l[None, :, :]) ** 2, axis=2), axis=1)
        picked: List[int] = []
        for _ in range(b):
            noisy_d2 = min_d2 + rng.uniform(0.0, 1e-12, size=len(min_d2))
            best = int(np.argmax(noisy_d2))
            picked.append(unlabeled_idx[best])
            d2_new = np.sum((X_u - X_u[best]) ** 2, axis=1)
            min_d2 = np.minimum(min_d2, d2_new)
            min_d2[best] = -1.0
        return picked

    raise ValueError(f"Unknown strategy: {strategy}")


def make_al_dataset(regime: str, n_pool: int = 400, n_test: int = 300, seed: int = 0):
    rng = np.random.default_rng(seed)
    n = n_pool + n_test
    if regime == "concentric_rings":
        r = np.concatenate([rng.normal(1.0, 0.32, n // 2), rng.normal(2.4, 0.35, n - n // 2)])
        th = rng.uniform(0, 2 * np.pi, n)
        X = np.column_stack([r * np.cos(th), r * np.sin(th)])
        y = np.concatenate([np.zeros(n // 2), np.ones(n - n // 2)])
    elif regime == "rare_cluster_imbalanced":
        n_pos = int(0.15 * n)
        n_neg = n - n_pos
        X_neg = rng.normal([0.0, 0.0], 1.3, size=(n_neg, 2))
        X_pos = rng.normal([2.0, 1.5], 0.65, size=(n_pos, 2))
        X = np.vstack([X_neg, X_pos])
        y = np.concatenate([np.zeros(n_neg), np.ones(n_pos)])
    elif regime == "four_clusters_xor":
        q = n // 4
        c0 = rng.normal([-1.2, -1.2], 0.65, size=(q, 2))
        c1 = rng.normal([1.2, 1.2], 0.65, size=(q, 2))
        c2 = rng.normal([-1.2, 1.2], 0.65, size=(q, 2))
        c3 = rng.normal([1.2, -1.2], 0.65, size=(n - 3 * q, 2))
        X = np.vstack([c0, c1, c2, c3])
        y = np.concatenate([np.zeros(2 * q), np.ones(n - 2 * q)])
    else:
        raise ValueError(regime)
    perm = rng.permutation(n)
    X, y = X[perm], y[perm]
    return X[:n_pool], y[:n_pool], X[n_pool:], y[n_pool:]
