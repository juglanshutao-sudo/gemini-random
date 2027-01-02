"""Extreme class imbalance remedies V2: exact cancelled Focal Loss gradient, centered SMOTE, tie-safe PR-AUC, stratified splits."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-z))


def pr_auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Tie-invariant step-wise PR-AUC (matches sklearn average_precision_score)."""
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(y_score, dtype=float)
    total_pos = int(np.sum(y == 1))
    if total_pos == 0:
        return 0.0
    order = np.argsort(-s, kind="mergesort")
    s_sorted = s[order]
    y_sorted = y[order]
    distinct = np.r_[np.where(np.diff(s_sorted) != 0)[0], len(s_sorted) - 1]
    tp = np.cumsum(y_sorted)[distinct]
    fp = (distinct + 1) - tp
    rec = tp / total_pos
    prec = tp / np.maximum(tp + fp, 1)
    rec_prev = np.r_[0.0, rec[:-1]]
    return float(np.sum((rec - rec_prev) * prec))


def f1_score_binary(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(y_pred, dtype=int)
    tp = int(np.sum((y == 1) & (p == 1)))
    fp = int(np.sum((y == 0) & (p == 1)))
    fn = int(np.sum((y == 1) & (p == 0)))
    denom = 2 * tp + fp + fn
    return float(2 * tp / denom) if denom > 0 else 0.0


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    y = np.asarray(y_true, dtype=float)
    p = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for i in range(n_bins):
        mask = (p >= edges[i]) & (p <= edges[i + 1] if i == n_bins - 1 else p < edges[i + 1])
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(p[mask])) - float(np.mean(y[mask])))
    return float(ece)


def fit_logistic_gd(
    X: np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None = None,
    lr: float = 0.25, steps: int = 300, l2: float = 1e-3
) -> Tuple[np.ndarray, float]:
    n, d = X.shape
    w = np.zeros(d, dtype=float)
    b = 0.0
    sw = np.ones(n, dtype=float) if sample_weight is None else np.asarray(sample_weight, dtype=float)
    mean_sw = float(np.mean(sw))
    if mean_sw <= 0.0:
        raise ValueError("sample_weight must have positive mean.")
    sw = sw / mean_sw
    for _ in range(steps):
        z = X @ w + b
        p = _sigmoid(z)
        err = (p - y) * sw
        grad_w = (X.T @ err) / n + l2 * w
        grad_b = float(np.mean(err))
        w -= lr * grad_w
        b -= lr * grad_b
    return w, b


def focal_loss_dz(z: np.ndarray, y: np.ndarray, gamma: float = 2.0, alpha: float = 0.75) -> np.ndarray:
    """Exact analytically cancelled dL/dz for Binary Focal Loss (zero 1/p_t vanishing at large |z|)."""
    z = np.asarray(z, dtype=float)
    y = np.asarray(y, dtype=float)
    p = _sigmoid(z)
    y_sign = np.where(y == 1.0, 1.0, -1.0)
    log_pt = -np.logaddexp(0.0, -y_sign * z)
    alpha_t = np.where(y == 1.0, alpha, 1.0 - alpha)
    return np.where(
        y == 1.0,
        -alpha_t * ((1.0 - p) ** gamma) * ((1.0 - p) - gamma * p * log_pt),
        alpha_t * (p ** gamma) * (p - gamma * (1.0 - p) * log_pt),
    )


def fit_focal_loss_gd(
    X: np.ndarray, y: np.ndarray, gamma: float = 2.0, alpha: float = 0.75,
    lr: float = 0.30, steps: int = 300, l2: float = 1e-3
) -> Tuple[np.ndarray, float]:
    """Binary Focal Loss trained with exact analytically cancelled gradient (matched 300 GD steps)."""
    n, d = X.shape
    w = np.zeros(d, dtype=float)
    b = 0.0
    for _ in range(steps):
        z = X @ w + b
        dz = focal_loss_dz(z, y, gamma=gamma, alpha=alpha)
        grad_w = (X.T @ dz) / n + l2 * w
        grad_b = float(np.mean(dz))
        w -= lr * grad_w
        b -= lr * grad_b
    return w, b


def smote_oversample(X: np.ndarray, y: np.ndarray, k_neighbors: int = 5, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    """Leak-free SMOTE with mean-centered distance matrix (avoids catastrophic cancellation)."""
    rng = np.random.default_rng(seed)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    n_pos, n_neg = len(pos_idx), len(neg_idx)
    if n_pos < 2 or n_pos >= n_neg:
        return X.copy(), y.copy()
    X_pos = X[pos_idx]
    Xc = X_pos - np.mean(X_pos, axis=0, keepdims=True)
    sq = np.sum(Xc * Xc, axis=1, keepdims=True)
    dists = np.maximum(sq + sq.T - 2.0 * (Xc @ Xc.T), 0.0)
    np.fill_diagonal(dists, np.inf)
    k = min(k_neighbors, n_pos - 1)
    nn_idx = np.argsort(dists, axis=1)[:, :k]

    n_synth = n_neg - n_pos
    base_choices = rng.integers(0, n_pos, size=n_synth)
    nbr_choices = rng.integers(0, k, size=n_synth)
    lam = rng.random((n_synth, 1))
    X_base = X_pos[base_choices]
    X_nbr = X_pos[nn_idx[base_choices, nbr_choices]]
    X_syn = X_base + lam * (X_nbr - X_base)
    y_syn = np.ones(n_synth, dtype=int)
    return np.vstack([X, X_syn]), np.concatenate([y, y_syn])


def tune_f1_threshold(y_val: np.ndarray, p_val: np.ndarray) -> float:
    best_t, best_f1 = 0.5, -1.0
    for t in np.linspace(0.02, 0.90, 89):
        f1 = f1_score_binary(y_val, (p_val >= t).astype(int))
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
    return best_t


def generate_imbalanced(ratio: int, seed: int, n_total: int = 3600):
    """Generate stratified train/test split with exact imbalance ratio."""
    rng = np.random.default_rng(seed)
    n_pos = max(40, int(round(n_total / (ratio + 1))))
    n_neg = n_total - n_pos
    d = 8
    X_neg = rng.normal(0.0, 1.0, size=(n_neg, d))
    mean_pos = np.array([1.25, -1.05, 0.85, -0.65, 0.4, 0.0, 0.0, 0.0])
    X_pos = rng.normal(mean_pos, 1.05, size=(n_pos, d))
    # Stratified 65/35 split
    p_perm = rng.permutation(n_pos)
    n_perm = rng.permutation(n_neg)
    p_tr = int(0.65 * n_pos)
    n_tr = int(0.65 * n_neg)
    Xtr = np.vstack([X_pos[p_perm[:p_tr]], X_neg[n_perm[:n_tr]]])
    ytr = np.concatenate([np.ones(p_tr, dtype=int), np.zeros(n_tr, dtype=int)])
    Xte = np.vstack([X_pos[p_perm[p_tr:]], X_neg[n_perm[n_tr:]]])
    yte = np.concatenate([np.ones(n_pos - p_tr, dtype=int), np.zeros(n_neg - n_tr, dtype=int)])
    tr_shuf = rng.permutation(len(ytr))
    te_shuf = rng.permutation(len(yte))
    return Xtr[tr_shuf], ytr[tr_shuf], Xte[te_shuf], yte[te_shuf]
