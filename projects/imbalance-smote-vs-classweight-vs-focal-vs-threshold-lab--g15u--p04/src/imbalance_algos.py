"""From-scratch imbalanced binary classification: Baseline, Class-Weight, SMOTE, Focal Loss, Threshold Moving."""

from typing import Tuple
import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


def pr_auc_score(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Exact Average Precision (area under precision-recall curve)."""
    y_true = np.asarray(y_true, dtype=np.int64)
    n_pos = int(np.sum(y_true == 1))
    if n_pos == 0:
        return 0.0
    order = np.argsort(-y_score)
    yt = y_true[order]
    tp = np.cumsum(yt == 1)
    prec = tp / np.arange(1, len(yt) + 1, dtype=np.float64)
    return float(np.sum(prec[yt == 1]) / n_pos)


def f1_score_binary(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    tp = float(np.sum((y_true == 1) & (y_pred == 1)))
    fp = float(np.sum((y_true == 0) & (y_pred == 1)))
    fn = float(np.sum((y_true == 1) & (y_pred == 0)))
    denom = 2.0 * tp + fp + fn
    return (2.0 * tp / denom) if denom > 0 else 0.0


def expected_calibration_error(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for b in range(n_bins):
        lo, hi = bins[b], bins[b + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if b == n_bins - 1 else y_prob < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(y_true[mask])) - float(np.mean(y_prob[mask])))
    return float(ece)


def fit_logistic_gd(
    X: np.ndarray,
    y: np.ndarray,
    sample_weight: np.ndarray = None,
    lam: float = 1e-3,
    lr: float = 0.4,
    steps: int = 300,
) -> Tuple[np.ndarray, float]:
    n, d = X.shape
    sw = np.ones(n, dtype=np.float64) if sample_weight is None else np.asarray(sample_weight, dtype=np.float64)
    sw = sw / np.mean(sw)
    w = np.zeros(d, dtype=np.float64)
    p0 = np.clip(float(np.sum(sw * y) / np.sum(sw)), 1e-5, 1.0 - 1e-5)
    b = float(np.log(p0 / (1.0 - p0)))

    for _ in range(steps):
        p = _sigmoid(X @ w + b)
        diff = sw * (p - y)
        gw = (X.T @ diff) / n + lam * w
        gb = float(np.mean(diff))
        w -= lr * gw
        b -= lr * gb
    return w, b


def fit_focal_loss_gd(
    X: np.ndarray,
    y: np.ndarray,
    gamma: float = 2.0,
    alpha: float = 0.75,
    lam: float = 1e-3,
    lr: float = 0.4,
    steps: int = 350,
) -> Tuple[np.ndarray, float]:
    """Lin et al. (2017) Binary Focal Loss via exact gradient of -alpha_t (1-p_t)^gamma log(p_t)."""
    n, d = X.shape
    w = np.zeros(d, dtype=np.float64)
    p0 = np.clip(float(np.mean(y)), 1e-5, 1.0 - 1e-5)
    b = float(np.log(p0 / (1.0 - p0)))
    alpha_t = np.where(y == 1, alpha, 1.0 - alpha)

    for _ in range(steps):
        z = np.clip(X @ w + b, -25.0, 25.0)
        p = _sigmoid(z)
        pt = np.where(y == 1, p, 1.0 - p)
        pt_safe = np.clip(pt, 1e-7, 1.0 - 1e-7)
        # Exact derivative dL/dz for focal loss
        dL_dpt = -alpha_t * ((1.0 - pt_safe) ** gamma / pt_safe - gamma * (1.0 - pt_safe) ** (gamma - 1.0) * np.log(pt_safe))
        dpt_dz = np.where(y == 1, p * (1.0 - p), -p * (1.0 - p))
        dz = dL_dpt * dpt_dz
        gw = (X.T @ dz) / n + lam * w
        gb = float(np.mean(dz))
        w -= lr * gw
        b -= lr * gb
    return w, b


def smote_oversample(X: np.ndarray, y: np.ndarray, k_neighbors: int = 5, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    """Chawla et al. (2002) SMOTE synthetic minority oversampling to 1:1 balance."""
    rng = np.random.default_rng(seed)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    n_pos, n_neg = len(pos_idx), len(neg_idx)
    if n_pos <= 1 or n_pos >= n_neg:
        return X.copy(), y.copy()

    X_pos = X[pos_idx]
    sq = np.sum(X_pos * X_pos, axis=1, keepdims=True)
    D2 = np.maximum(sq + sq.T - 2.0 * (X_pos @ X_pos.T), 0.0)
    np.fill_diagonal(D2, np.inf)
    k = min(k_neighbors, n_pos - 1)
    nn_idx = np.argsort(D2, axis=1)[:, :k]

    n_synth = n_neg - n_pos
    chosen = rng.integers(0, n_pos, size=n_synth)
    nbr_pick = rng.integers(0, k, size=n_synth)
    lam = rng.random((n_synth, 1))
    X_synth = X_pos[chosen] + lam * (X_pos[nn_idx[chosen, nbr_pick]] - X_pos[chosen])
    X_out = np.vstack([X, X_synth])
    y_out = np.concatenate([y, np.ones(n_synth, dtype=y.dtype)])
    return X_out, y_out


def tune_f1_threshold(y_val: np.ndarray, probs_val: np.ndarray) -> float:
    qs = np.unique(np.concatenate([np.linspace(0.02, 0.90, 45), np.quantile(probs_val, np.linspace(0.5, 0.995, 30))]))
    best_t, best_f1 = 0.5, -1.0
    for t in qs:
        f1 = f1_score_binary(y_val, (probs_val >= t).astype(np.int64))
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
    return best_t


def generate_imbalanced(n_total: int = 2000, ratio: int = 20, d: int = 8, sep: float = 2.2, seed: int = 0):
    rng = np.random.default_rng(seed)
    n_pos = max(12, n_total // (ratio + 1))
    n_neg = n_total - n_pos
    mu_pos = np.zeros(d)
    mu_pos[0] = sep
    mu_pos[1] = 0.6 * sep
    X_neg = rng.normal(0.0, 1.0, (n_neg, d))
    X_pos = rng.normal(mu_pos, 1.0, (n_pos, d))
    X = np.vstack([X_neg, X_pos])
    y = np.concatenate([np.zeros(n_neg, dtype=np.int64), np.ones(n_pos, dtype=np.int64)])
    perm = rng.permutation(n_total)
    X, y = X[perm], y[perm]
    split = int(0.65 * n_total)
    return X[:split], y[:split], X[split:], y[split:]
