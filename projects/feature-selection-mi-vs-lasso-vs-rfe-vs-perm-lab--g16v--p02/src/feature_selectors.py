"""Feature Selection Methods from scratch: Mutual Information, L1 Lasso CD, Ridge RFE, Permutation Importance (RBF Kernel Ridge)."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / max(ss_tot, 1e-12)


def support_f1(selected: np.ndarray, true_support: np.ndarray) -> float:
    s_set = set(int(i) for i in selected)
    t_set = set(int(i) for i in true_support)
    tp = len(s_set & t_set)
    denom = len(s_set) + len(t_set)
    return float(2 * tp / denom) if denom > 0 else 0.0


def select_mutual_info(X: np.ndarray, y: np.ndarray, k: int, n_bins: int = 8) -> Tuple[np.ndarray, np.ndarray]:
    """Quantile-binned Mutual Information I(X_j; Y) per feature."""
    n, d = X.shape
    y_edges = np.unique(np.quantile(y, np.linspace(0.0, 1.0, n_bins + 1)[1:-1]))
    yb = np.searchsorted(y_edges, y, side="right")
    ny = int(np.max(yb)) + 1
    py = np.bincount(yb, minlength=ny) / n
    scores = np.zeros(d, dtype=float)
    for j in range(d):
        x_edges = np.unique(np.quantile(X[:, j], np.linspace(0.0, 1.0, n_bins + 1)[1:-1]))
        xb = np.searchsorted(x_edges, X[:, j], side="right")
        nx = int(np.max(xb)) + 1
        px = np.bincount(xb, minlength=nx) / n
        joint = np.bincount(xb * ny + yb, minlength=nx * ny).reshape(nx, ny) / n
        outer = px[:, None] * py[None, :]
        mask = (joint > 0.0) & (outer > 0.0)
        scores[j] = float(np.sum(joint[mask] * np.log(joint[mask] / outer[mask])))
    top_idx = np.argsort(-scores, kind="mergesort")[:k]
    return np.sort(top_idx), scores


def select_lasso_cd(X: np.ndarray, y: np.ndarray, k: int, lam: float = 0.08, max_iter: int = 120) -> Tuple[np.ndarray, np.ndarray]:
    """L1 Lasso via cyclic Coordinate Descent with soft-thresholding on standardized features."""
    n, d = X.shape
    yc = y - np.mean(y)
    w = np.zeros(d, dtype=float)
    col_norm2 = np.sum(X * X, axis=0) / n + 1e-12
    resid = yc.copy()
    for _ in range(max_iter):
        max_delta = 0.0
        for j in range(d):
            old = w[j]
            rho = float(np.dot(X[:, j], resid)) / n + old * col_norm2[j]
            if rho > lam:
                new = (rho - lam) / col_norm2[j]
            elif rho < -lam:
                new = (rho + lam) / col_norm2[j]
            else:
                new = 0.0
            delta = new - old
            if delta != 0.0:
                w[j] = new
                resid -= delta * X[:, j]
                if abs(delta) > max_delta:
                    max_delta = abs(delta)
        if max_delta < 1e-5:
            break
    scores = np.abs(w)
    top_idx = np.argsort(-scores, kind="mergesort")[:k]
    return np.sort(top_idx), scores


def _fit_ridge(X: np.ndarray, y: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    n, d = X.shape
    A = (X.T @ X) / n + alpha * np.eye(d)
    rhs = (X.T @ (y - np.mean(y))) / n
    return np.linalg.solve(A, rhs)


def select_rfe_ridge(X: np.ndarray, y: np.ndarray, k: int, alpha: float = 1.0, step: int = 3) -> Tuple[np.ndarray, np.ndarray]:
    """Recursive Feature Elimination using Ridge regression coefficients."""
    d = X.shape[1]
    active = np.arange(d)
    ranks = np.zeros(d, dtype=float)
    rank_val = 1.0
    while len(active) > k:
        w = np.abs(_fit_ridge(X[:, active], y, alpha=alpha))
        drop_cnt = min(step, len(active) - k)
        order = np.argsort(w, kind="mergesort")
        dropped = active[order[:drop_cnt]]
        ranks[dropped] = rank_val
        rank_val += 1.0
        active = np.sort(active[order[drop_cnt:]])
    w_final = np.abs(_fit_ridge(X[:, active], y, alpha=alpha))
    ranks[active] = rank_val + w_final / (np.max(w_final) + 1e-12)
    return np.sort(active), ranks


def _fit_krr_rbf(X_tr: np.ndarray, y_tr: np.ndarray, gamma: float = 0.04, alpha: float = 0.2):
    sq = np.sum(X_tr * X_tr, axis=1, keepdims=True)
    K = np.exp(-gamma * np.maximum(sq + sq.T - 2.0 * (X_tr @ X_tr.T), 0.0))
    ym = float(np.mean(y_tr))
    coef = np.linalg.solve(K + alpha * np.eye(len(y_tr)), y_tr - ym)
    return X_tr, coef, ym, gamma


def _pred_krr_rbf(model, X_te: np.ndarray) -> np.ndarray:
    X_tr, coef, ym, gamma = model
    sq1 = np.sum(X_te * X_te, axis=1, keepdims=True)
    sq2 = np.sum(X_tr * X_tr, axis=1, keepdims=True)
    K = np.exp(-gamma * np.maximum(sq1 + sq2.T - 2.0 * (X_te @ X_tr.T), 0.0))
    return K @ coef + ym


def select_permutation_krr(X: np.ndarray, y: np.ndarray, k: int, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    """Held-out inner-validation Permutation Importance on RBF Kernel Ridge (captures nonlinear interactions)."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    n_val = max(40, n // 4)
    perm = rng.permutation(n)
    val_i, sub_i = perm[:n_val], perm[n_val:]
    gamma = 1.0 / max(d, 1)
    model = _fit_krr_rbf(X[sub_i], y[sub_i], gamma=gamma, alpha=0.15)
    X_val, y_val = X[val_i], y[val_i]
    base_mse = float(np.mean((y_val - _pred_krr_rbf(model, X_val)) ** 2))
    scores = np.zeros(d, dtype=float)
    for j in range(d):
        deltas = []
        for _ in range(3):
            Xp = X_val.copy()
            Xp[:, j] = rng.permutation(Xp[:, j])
            mse_p = float(np.mean((y_val - _pred_krr_rbf(model, Xp)) ** 2))
            deltas.append(mse_p - base_mse)
        scores[j] = float(np.mean(deltas))
    top_idx = np.argsort(-scores, kind="mergesort")[:k]
    return np.sort(top_idx), scores


def generate_fs_regime(name: str, seed: int, n_train: int = 260, n_test: int = 140, d: int = 40):
    rng = np.random.default_rng(seed)
    n = n_train + n_test
    X = rng.normal(0.0, 1.0, size=(n, d))
    true_support = np.array([0, 1, 2, 3, 4], dtype=int)
    if name == "linear_sparse":
        y = 2.4 * X[:, 0] - 2.0 * X[:, 1] + 1.8 * X[:, 2] - 1.5 * X[:, 3] + 1.2 * X[:, 4] + rng.normal(0, 0.6, n)
    elif name == "collinear_groups":
        # Make features 5..14 strongly correlated (rho~0.90) with 0..4
        for g in range(5):
            for c in range(2):
                X[:, 5 + g * 2 + c] = 0.90 * X[:, g] + np.sqrt(1.0 - 0.81) * rng.normal(0, 1, n)
        y = 2.2 * X[:, 0] - 1.9 * X[:, 1] + 1.7 * X[:, 2] - 1.5 * X[:, 3] + 1.3 * X[:, 4] + rng.normal(0, 0.5, n)
    elif name == "nonlinear_interaction":
        y = 2.5 * (X[:, 0] * X[:, 1]) + 2.0 * np.sin(1.8 * X[:, 2]) + 1.4 * (X[:, 3] ** 2 - 1.0) - 1.6 * np.abs(X[:, 4]) + rng.normal(0, 0.4, n)
    else:  # noisy_redundant
        y = 1.6 * X[:, 0] - 1.4 * X[:, 1] + 1.2 * X[:, 2] - 1.1 * X[:, 3] + 1.0 * X[:, 4] + rng.normal(0, 1.8, n)
    return X[:n_train], y[:n_train], X[n_train:], y[n_train:], true_support
