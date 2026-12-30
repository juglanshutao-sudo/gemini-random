"""Pure NumPy/SciPy Unsupervised Anomaly Detection Lab: Mahalanobis, Isolation Forest, LOF, and RBF OC-SVM."""
import numpy as np
from scipy.spatial.distance import cdist


def generate_anomaly_dataset(regime, n_inliers=300, n_outliers=20, seed=0):
    """Generate 4 canonical anomaly regimes returning (X, y) where y=1 is anomaly."""
    rng = np.random.default_rng(seed)
    if regime == "global_elliptical":
        cov = np.array([[2.0, 1.4], [1.4, 1.5]])
        X_in = rng.multivariate_normal([0.0, 0.0], cov, size=n_inliers)
        X_out = rng.uniform(-6.5, 6.5, size=(n_outliers, 2))
        inv_cov = np.linalg.inv(cov)
        d2 = np.einsum("ij,jk,ik->i", X_out, inv_cov, X_out)
        while np.any(d2 < 14.0):
            bad = d2 < 14.0
            X_out[bad] = rng.uniform(-7.0, 7.0, size=(int(np.sum(bad)), 2))
            d2 = np.einsum("ij,jk,ik->i", X_out, inv_cov, X_out)
    elif regime == "multi_density_local":
        n1 = n_inliers // 2
        n2 = n_inliers - n1
        c1 = rng.normal([-4.0, 0.0], 0.25, size=(n1, 2))
        c2 = rng.normal([3.5, 0.0], 1.8, size=(n2, 2))
        X_in = np.vstack([c1, c2])
        angles = rng.uniform(0, 2 * np.pi, size=n_outliers)
        radii = rng.uniform(1.15, 1.55, size=n_outliers)
        X_out = np.column_stack([-4.0 + radii * np.cos(angles), radii * np.sin(angles)])
    elif regime == "nonconvex_ring":
        angles = rng.uniform(0, 2 * np.pi, size=n_inliers)
        radii = rng.normal(3.5, 0.25, size=n_inliers)
        X_in = np.column_stack([radii * np.cos(angles), radii * np.sin(angles)])
        out_ang = rng.uniform(0, 2 * np.pi, size=n_outliers)
        out_rad = np.sqrt(rng.uniform(0.0, 1.0, size=n_outliers)) * 2.1
        X_out = np.column_stack([out_rad * np.cos(out_ang), out_rad * np.sin(out_ang)])
    elif regime == "high_dim_noise":
        X_in_sig = rng.normal(0.0, 1.0, size=(n_inliers, 2))
        angles = rng.uniform(0, 2 * np.pi, size=n_outliers)
        X_out_sig = np.column_stack([5.5 * np.cos(angles), 5.5 * np.sin(angles)])
        X_in_noise = rng.normal(0.0, 1.0, size=(n_inliers, 18))
        X_out_noise = rng.normal(0.0, 1.0, size=(n_outliers, 18))
        X_in = np.hstack([X_in_sig, X_in_noise])
        X_out = np.hstack([X_out_sig, X_out_noise])
    else:
        raise ValueError(f"Unknown regime: {regime}")

    X = np.vstack([X_in, X_out])
    y = np.concatenate([np.zeros(len(X_in), dtype=np.int64), np.ones(len(X_out), dtype=np.int64)])
    perm = rng.permutation(len(y))
    return X[perm], y[perm]


def score_mahalanobis(X):
    """Regularized Mahalanobis distance anomaly score (higher = more anomalous)."""
    X = np.asarray(X, dtype=np.float64)
    mu = np.mean(X, axis=0)
    xc = X - mu
    cov = np.cov(xc, rowvar=False) + 1e-6 * np.eye(X.shape[1])
    inv_cov = np.linalg.inv(cov)
    return np.sqrt(np.clip(np.einsum("ij,jk,ik->i", xc, inv_cov, xc), 0.0, None))


def _c_factor(n):
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (np.log(n - 1.0) + 0.5772156649) - 2.0 * (n - 1.0) / n


def _build_itree(X_sub, depth, max_depth, rng):
    n, d = X_sub.shape
    if depth >= max_depth or n <= 1:
        return ("leaf", n)
    feat = int(rng.integers(0, d))
    lo, hi = float(np.min(X_sub[:, feat])), float(np.max(X_sub[:, feat]))
    if hi <= lo + 1e-12:
        return ("leaf", n)
    split = float(rng.uniform(lo, hi))
    left_mask = X_sub[:, feat] < split
    return (
        "node",
        feat,
        split,
        _build_itree(X_sub[left_mask], depth + 1, max_depth, rng),
        _build_itree(X_sub[~left_mask], depth + 1, max_depth, rng),
    )


def _path_lengths(node, X, depth, out, idx):
    if len(idx) == 0:
        return
    if node[0] == "leaf":
        out[idx] = depth + _c_factor(node[1])
        return
    _, feat, split, left, right = node
    mask = X[idx, feat] < split
    _path_lengths(left, X, depth + 1, out, idx[mask])
    _path_lengths(right, X, depth + 1, out, idx[~mask])


def score_iforest(X, n_estimators=100, max_samples=256, seed=0):
    """Exact Liu, Ting & Zhou (2008) Isolation Forest anomaly score s(x) = 2^(-E[h(x)] / c(psi))."""
    X = np.asarray(X, dtype=np.float64)
    n = X.shape[0]
    psi = min(n, max_samples)
    max_depth = int(np.ceil(np.log2(max(psi, 2))))
    rng = np.random.default_rng(seed)
    total_h = np.zeros(n, dtype=np.float64)
    all_idx = np.arange(n)
    for _ in range(n_estimators):
        sub_idx = rng.choice(n, size=psi, replace=False)
        tree = _build_itree(X[sub_idx], 0, max_depth, rng)
        h = np.empty(n, dtype=np.float64)
        _path_lengths(tree, X, 0, h, all_idx)
        total_h += h
    avg_h = total_h / n_estimators
    return 2.0 ** (-avg_h / max(_c_factor(psi), 1e-12))


def score_lof(X, n_neighbors=20):
    """Exact Breunig et al. (2000) Local Outlier Factor (LOF)."""
    X = np.asarray(X, dtype=np.float64)
    n = X.shape[0]
    k = min(n_neighbors, n - 1)
    if k < 1:
        raise ValueError("n_neighbors must be >= 1 and < n_samples")
    D = cdist(X, X, metric="euclidean")
    np.fill_diagonal(D, np.inf)
    # k nearest neighbor indices for each point
    knn_idx = np.argpartition(D, k, axis=1)[:, :k]
    knn_dists = np.take_along_axis(D, knn_idx, axis=1)
    k_dist = np.max(knn_dists, axis=1)
    # reachability distance: max(k_dist(o), d(p, o))
    reach_dists = np.maximum(k_dist[knn_idx], knn_dists)
    lrd = 1.0 / np.clip(np.mean(reach_dists, axis=1), 1e-12, None)
    lof = np.mean(lrd[knn_idx], axis=1) / lrd
    return lof


def _project_capped_simplex(v, cap):
    """Euclidean projection onto {a: 0 <= a_i <= cap, sum(a_i) = 1} via bisection."""
    lo = float(np.min(v) - cap)
    hi = float(np.max(v))
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        s = float(np.sum(np.clip(v - mid, 0.0, cap)))
        if s > 1.0:
            lo = mid
        else:
            hi = mid
    return np.clip(v - 0.5 * (lo + hi), 0.0, cap)


def score_ocsvm(X, nu=0.25, n_iter=80):
    """RBF One-Class SVM via projected gradient on the Scholkopf et al. (2001) dual QP."""
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    X_std = (X - np.mean(X, axis=0)) / np.clip(np.std(X, axis=0), 1e-8, None)
    D2 = cdist(X_std, X_std, metric="sqeuclidean")
    k_bw = min(15, n - 1)
    knn_d2 = np.partition(D2, k_bw, axis=1)[:, k_bw]
    gamma = 0.5 / max(float(np.median(knn_d2)), 1e-6)
    K = np.exp(-gamma * D2)

    cap = 1.0 / (nu * n)
    alpha = np.full(n, 1.0 / n, dtype=np.float64)
    # Step size bounded by 1 / L where L <= spectral norm of K
    lip = float(np.max(np.sum(K, axis=1)))
    step = 1.0 / max(lip, 1e-8)
    for _ in range(n_iter):
        grad = K @ alpha
        alpha = _project_capped_simplex(alpha - step * grad, cap)
    # Decision value f(x) = sum_j alpha_j K(x, x_j); lower f(x) => more anomalous
    return -(K @ alpha)


def roc_auc_pure(y_true, scores):
    y_true = np.asarray(y_true, dtype=np.int64)
    scores = np.asarray(scores, dtype=np.float64)
    order = np.argsort(-scores, kind="mergesort")
    y_sorted = y_true[order]
    n_pos = int(np.sum(y_true == 1))
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("y_true must contain both positive and negative samples")
    tps = np.cumsum(y_sorted == 1)
    fps = np.cumsum(y_sorted == 0)
    tpr = np.concatenate([[0.0], tps / n_pos])
    fpr = np.concatenate([[0.0], fps / n_neg])
    return float(np.trapezoid(tpr, fpr))


def pr_auc_pure(y_true, scores):
    y_true = np.asarray(y_true, dtype=np.int64)
    scores = np.asarray(scores, dtype=np.float64)
    order = np.argsort(-scores, kind="mergesort")
    y_sorted = y_true[order]
    n_pos = int(np.sum(y_true == 1))
    if n_pos == 0:
        raise ValueError("y_true must contain positive samples")
    tps = np.cumsum(y_sorted == 1)
    ranks = np.arange(1, len(y_true) + 1)
    prec = tps / ranks
    return float(np.sum(prec[y_sorted == 1]) / n_pos)


def evaluate_detector(scores, y):
    return {
        "pr_auc": pr_auc_pure(y, scores),
        "roc_auc": roc_auc_pure(y, scores),
    }
