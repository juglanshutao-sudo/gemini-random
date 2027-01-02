"""Feature Selection Algorithms (V2): Mutual Info, CV-Tuned L1 Lasso CD, Step-1 Ridge RFE, Permutation KRR."""
from __future__ import annotations
from typing import Tuple
import numpy as np


def _quantile_bin(arr: np.ndarray, n_bins: int = 8) -> np.ndarray:
    qs = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(arr, qs))
    if len(edges) <= 2:
        return np.zeros(len(arr), dtype=np.int64)
    return np.clip(np.digitize(arr, edges[1:-1], right=False), 0, len(edges) - 2)


def _validate_k(k: int, d: int):
    if k < 0 or k > d:
        raise ValueError(f"k must satisfy 0 <= k <= d ({d}), got {k}.")


def select_mutual_info(X: np.ndarray, y: np.ndarray, k: int, n_bins: int = 8) -> Tuple[np.ndarray, np.ndarray]:
    """Plug-in Mutual Information with Miller-Madow finite-sample bias correction."""
    n, d = X.shape
    _validate_k(k, d)
    if k == 0:
        return np.array([], dtype=np.int64), np.zeros(d, dtype=np.float64)
    yb = _quantile_bin(y, n_bins)
    py = np.bincount(yb, minlength=n_bins).astype(np.float64) / n
    scores = np.zeros(d, dtype=np.float64)
    for j in range(d):
        if np.std(X[:, j]) < 1e-12:
            scores[j] = 0.0
            continue
        xb = _quantile_bin(X[:, j], n_bins)
        px = np.bincount(xb, minlength=n_bins).astype(np.float64) / n
        joint = np.zeros((n_bins, n_bins), dtype=np.float64)
        np.add.at(joint, (xb, yb), 1.0)
        joint /= n
        mi = 0.0
        nz = 0
        for a in range(n_bins):
            if px[a] <= 0.0:
                continue
            for b in range(n_bins):
                if joint[a, b] > 0.0 and py[b] > 0.0:
                    mi += joint[a, b] * np.log(joint[a, b] / (px[a] * py[b]))
                    nz += 1
        # Miller-Madow correction
        nx = int(np.sum(px > 0.0))
        ny = int(np.sum(py > 0.0))
        mm_bias = max(0, nz - nx - ny + 1) / (2.0 * n)
        scores[j] = max(0.0, mi - mm_bias)
    top = np.argsort(-scores, kind="mergesort")[:k]
    return np.sort(top), scores


def _lasso_cd_fit(Xs: np.ndarray, yc: np.ndarray, lam: float, max_iter: int = 250, tol: float = 1e-5) -> np.ndarray:
    n, d = Xs.shape
    w = np.zeros(d, dtype=np.float64)
    col_norm2 = np.sum(Xs * Xs, axis=0) / n + 1e-12
    r = yc.copy()
    for _ in range(max_iter):
        max_delta = 0.0
        for j in range(d):
            xj = Xs[:, j]
            old_wj = w[j]
            rho = float(np.dot(xj, r)) / n + old_wj * col_norm2[j]
            if rho > lam:
                new_wj = (rho - lam) / col_norm2[j]
            elif rho < -lam:
                new_wj = (rho + lam) / col_norm2[j]
            else:
                new_wj = 0.0
            delta = new_wj - old_wj
            if delta != 0.0:
                w[j] = new_wj
                r -= delta * xj
                if abs(delta) > max_delta:
                    max_delta = abs(delta)
        if max_delta < tol:
            break
    return w


def select_lasso_cd(X: np.ndarray, y: np.ndarray, k: int, lam: float | None = None, max_iter: int = 250) -> Tuple[np.ndarray, np.ndarray]:
    """Standardized Coordinate-Descent L1 Lasso with internal 3-fold CV lambda selection when lam is None."""
    n, d = X.shape
    _validate_k(k, d)
    if k == 0:
        return np.array([], dtype=np.int64), np.zeros(d, dtype=np.float64)
    mu_x = np.mean(X, axis=0)
    sd_x = np.std(X, axis=0)
    valid = sd_x > 1e-12
    Xs = np.zeros_like(X, dtype=np.float64)
    Xs[:, valid] = (X[:, valid] - mu_x[valid]) / sd_x[valid]
    yc = y - np.mean(y)
    if lam is None:
        lam_max = float(np.max(np.abs(Xs.T @ yc)) / n) + 1e-12
        grid = [lam_max * f for f in (0.02, 0.06, 0.15, 0.35)]
        best_lam, best_mse = grid[1], float("inf")
        fold = max(1, n // 3)
        for cand in grid:
            mses = []
            for f_idx in range(3):
                s = f_idx * fold
                e = min(n, s + fold)
                if e <= s or e - s >= n:
                    continue
                mask = np.ones(n, dtype=bool)
                mask[s:e] = False
                wc = _lasso_cd_fit(Xs[mask], yc[mask], cand, max_iter=120)
                pred = Xs[~mask] @ wc
                mses.append(float(np.mean((yc[~mask] - pred) ** 2)))
            if mses and np.mean(mses) < best_mse:
                best_mse = float(np.mean(mses))
                best_lam = cand
        lam = best_lam
    w = _lasso_cd_fit(Xs, yc, lam, max_iter=max_iter)
    scores = np.abs(w)
    top = np.argsort(-scores, kind="mergesort")[:k]
    return np.sort(top), scores


def _fit_ridge(X: np.ndarray, y: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    n, d = X.shape
    A = (X.T @ X) / n + alpha * np.eye(d)
    b = (X.T @ y) / n
    return np.linalg.solve(A, b)


def select_rfe_ridge(X: np.ndarray, y: np.ndarray, k: int, alpha: float = 1.0, step: int = 1) -> Tuple[np.ndarray, np.ndarray]:
    """Standard Step-1 Recursive Feature Elimination using Ridge weights."""
    n, d = X.shape
    _validate_k(k, d)
    if step < 1:
        raise ValueError("step must be >= 1")
    if k == 0:
        return np.array([], dtype=np.int64), np.zeros(d, dtype=np.float64)
    active = list(range(d))
    rank_score = np.zeros(d, dtype=np.float64)
    elim_order = 1
    while len(active) > k:
        w = np.abs(_fit_ridge(X[:, active], y, alpha=alpha))
        n_drop = min(step, len(active) - k)
        drop_local = np.argsort(w)[:n_drop]
        for idx in sorted(drop_local, reverse=True):
            feat = active.pop(idx)
            rank_score[feat] = float(elim_order)
            elim_order += 1
    w_final = np.abs(_fit_ridge(X[:, active], y, alpha=alpha))
    max_w = float(np.max(w_final)) + 1e-12
    for pos, feat in enumerate(active):
        rank_score[feat] = float(elim_order) + float(w_final[pos]) / max_w
    return np.sort(np.array(active, dtype=np.int64)), rank_score


def _fit_krr_rbf(X_tr: np.ndarray, y_tr: np.ndarray, gamma: float, alpha: float = 0.1):
    sq = np.sum(X_tr * X_tr, axis=1, keepdims=True)
    K = np.exp(-gamma * np.maximum(0.0, sq + sq.T - 2.0 * (X_tr @ X_tr.T)))
    coef = np.linalg.solve(K + alpha * np.eye(len(X_tr)), y_tr)
    return coef


def _pred_krr_rbf(X_te: np.ndarray, X_tr: np.ndarray, coef: np.ndarray, gamma: float) -> np.ndarray:
    sq_te = np.sum(X_te * X_te, axis=1, keepdims=True)
    sq_tr = np.sum(X_tr * X_tr, axis=1, keepdims=True).T
    K = np.exp(-gamma * np.maximum(0.0, sq_te + sq_tr - 2.0 * (X_te @ X_tr.T)))
    return K @ coef


def select_permutation_krr(X: np.ndarray, y: np.ndarray, k: int, seed: int = 42, n_repeats: int = 3) -> Tuple[np.ndarray, np.ndarray]:
    """Nonlinear Kernel Ridge Regression + validation-split Permutation Importance."""
    n, d = X.shape
    _validate_k(k, d)
    if n < 2:
        raise ValueError("n must be >= 2 for train/validation split.")
    if k == 0:
        return np.array([], dtype=np.int64), np.zeros(d, dtype=np.float64)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    n_val = min(n - 1, max(1, n // 4))
    val_i, sub_i = perm[:n_val], perm[n_val:]
    X_sub, y_sub = X[sub_i], y[sub_i]
    X_val, y_val = X[val_i], y[val_i]
    gamma = 1.0 / max(1.0, float(d))
    coef = _fit_krr_rbf(X_sub, y_sub, gamma=gamma, alpha=0.1)
    base_mse = float(np.mean((y_val - _pred_krr_rbf(X_val, X_sub, coef, gamma)) ** 2))
    scores = np.zeros(d, dtype=np.float64)
    for j in range(d):
        diffs = []
        for _ in range(n_repeats):
            Xv = X_val.copy()
            Xv[:, j] = rng.permutation(Xv[:, j])
            mse = float(np.mean((y_val - _pred_krr_rbf(Xv, X_sub, coef, gamma)) ** 2))
            diffs.append(mse - base_mse)
        scores[j] = float(np.mean(diffs))
    top = np.argsort(-scores, kind="mergesort")[:k]
    return np.sort(top), scores


def generate_regime_data(regime: str, n: int = 260, d: int = 40, seed: int = 42):
    rng = np.random.default_rng(seed)
    X = rng.normal(0.0, 1.0, size=(n, d))
    true_idx = np.array([0, 1, 2, 3, 4], dtype=np.int64)
    if regime == "linear_sparse":
        y = 2.5 * X[:, 0] - 2.0 * X[:, 1] + 1.8 * X[:, 2] - 1.5 * X[:, 3] + 1.2 * X[:, 4] + rng.normal(0, 0.5, n)
    elif regime == "collinear_groups":
        for j in range(5):
            X[:, 5 + j] = 0.94 * X[:, j] + np.sqrt(1.0 - 0.94 ** 2) * rng.normal(0, 1.0, n)
        y = 2.2 * X[:, 0] - 1.9 * X[:, 1] + 1.7 * X[:, 2] - 1.4 * X[:, 3] + 1.3 * X[:, 4] + rng.normal(0, 0.5, n)
    elif regime == "nonlinear_interaction":
        y = (
            2.4 * X[:, 0] * X[:, 1]
            + 2.0 * np.sin(1.6 * X[:, 2])
            + 1.6 * (X[:, 3] ** 2 - 1.0)
            - 1.8 * np.abs(X[:, 4])
            + rng.normal(0, 0.4, n)
        )
    elif regime == "noisy_redundant":
        y = 2.0 * X[:, 0] - 1.8 * X[:, 1] + 1.5 * X[:, 2] - 1.2 * X[:, 3] + 1.0 * X[:, 4] + rng.normal(0, 1.6, n)
    else:
        raise ValueError(regime)
    X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-12)
    y = y - y.mean()
    return X, y, true_idx
