"""From-scratch AdaBoost, Exact-Split GBDT, Histogram-Binned GBDT, and Bagged Trees."""

from typing import List, Optional, Tuple
import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))


def roc_auc_score_binary(y_true: np.ndarray, y_score: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=np.int64)
    y_score = np.asarray(y_score, dtype=np.float64)
    pos = np.sum(y_true == 1)
    neg = np.sum(y_true == 0)
    if pos == 0 or neg == 0:
        return 0.5
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype=np.float64)
    ranks[order] = np.arange(1, len(y_score) + 1, dtype=np.float64)
    # Handle ties with average rank
    sorted_s = y_score[order]
    i = 0
    n = len(sorted_s)
    while i < n:
        j = i + 1
        while j < n and sorted_s[j] == sorted_s[i]:
            j += 1
        if j - i > 1:
            avg = 0.5 * (i + 1 + j)
            ranks[order[i:j]] = avg
        i = j
    sum_pos_ranks = float(np.sum(ranks[y_true == 1]))
    return (sum_pos_ranks - pos * (pos + 1) / 2.0) / (pos * neg)


def log_loss_binary(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    p = np.clip(y_prob, 1e-7, 1.0 - 1e-7)
    return float(-np.mean(y_true * np.log(p) + (1.0 - y_true) * np.log(1.0 - p)))


class RegTreeNode:
    __slots__ = ("feat", "thresh", "left", "right", "value")

    def __init__(self, value: float = 0.0, feat: int = -1, thresh: float = 0.0, left=None, right=None):
        self.value = value
        self.feat = feat
        self.thresh = thresh
        self.left = left
        self.right = right


def _fit_reg_tree_exact(X: np.ndarray, g: np.ndarray, h: np.ndarray, depth: int, max_depth: int, lam: float = 1.0) -> RegTreeNode:
    G = float(np.sum(g))
    H = float(np.sum(h))
    leaf_val = -G / (H + lam)
    if depth >= max_depth or len(g) < 6:
        return RegTreeNode(value=leaf_val)

    best_gain = 1e-7
    best_feat = -1
    best_thresh = 0.0
    parent_score = (G * G) / (H + lam)

    n_samples, n_features = X.shape
    for f in range(n_features):
        order = np.argsort(X[:, f])
        xf = X[order, f]
        gf = g[order]
        hf = h[order]
        g_cum = np.cumsum(gf)
        h_cum = np.cumsum(hf)
        valid = xf[:-1] < xf[1:]
        if not np.any(valid):
            continue
        gl = g_cum[:-1][valid]
        hl = h_cum[:-1][valid]
        gr = G - gl
        hr = H - hl
        gains = (gl * gl) / (hl + lam) + (gr * gr) / (hr + lam) - parent_score
        idx_rel = int(np.argmax(gains))
        if gains[idx_rel] > best_gain:
            best_gain = float(gains[idx_rel])
            best_feat = f
            pos = np.where(valid)[0][idx_rel]
            best_thresh = 0.5 * (xf[pos] + xf[pos + 1])

    if best_feat == -1:
        return RegTreeNode(value=leaf_val)

    mask = X[:, best_feat] <= best_thresh
    if not np.any(mask) or np.all(mask):
        return RegTreeNode(value=leaf_val)
    left = _fit_reg_tree_exact(X[mask], g[mask], h[mask], depth + 1, max_depth, lam)
    right = _fit_reg_tree_exact(X[~mask], g[~mask], h[~mask], depth + 1, max_depth, lam)
    return RegTreeNode(value=leaf_val, feat=best_feat, thresh=best_thresh, left=left, right=right)


def _fit_reg_tree_hist(X_bins: np.ndarray, bin_edges: List[np.ndarray], g: np.ndarray, h: np.ndarray, depth: int, max_depth: int, n_bins: int, lam: float = 1.0) -> RegTreeNode:
    G = float(np.sum(g))
    H = float(np.sum(h))
    leaf_val = -G / (H + lam)
    if depth >= max_depth or len(g) < 6:
        return RegTreeNode(value=leaf_val)

    best_gain = 1e-7
    best_feat = -1
    best_bin = -1
    parent_score = (G * G) / (H + lam)

    n_features = X_bins.shape[1]
    for f in range(n_features):
        bf = X_bins[:, f]
        g_hist = np.bincount(bf, weights=g, minlength=n_bins)
        h_hist = np.bincount(bf, weights=h, minlength=n_bins)
        gl = np.cumsum(g_hist)[:-1]
        hl = np.cumsum(h_hist)[:-1]
        gr = G - gl
        hr = H - hl
        valid = (hl > 0) & (hr > 0)
        if not np.any(valid):
            continue
        gains = np.where(valid, (gl * gl) / (hl + lam) + (gr * gr) / (hr + lam) - parent_score, -1.0)
        b_idx = int(np.argmax(gains))
        if gains[b_idx] > best_gain:
            best_gain = float(gains[b_idx])
            best_feat = f
            best_bin = b_idx

    if best_feat == -1:
        return RegTreeNode(value=leaf_val)

    mask = X_bins[:, best_feat] <= best_bin
    if not np.any(mask) or np.all(mask):
        return RegTreeNode(value=leaf_val)
    edges = bin_edges[best_feat]
    thresh = float(edges[min(best_bin, len(edges) - 1)])
    left = _fit_reg_tree_hist(X_bins[mask], bin_edges, g[mask], h[mask], depth + 1, max_depth, n_bins, lam)
    right = _fit_reg_tree_hist(X_bins[~mask], bin_edges, g[~mask], h[~mask], depth + 1, max_depth, n_bins, lam)
    return RegTreeNode(value=leaf_val, feat=best_feat, thresh=thresh, left=left, right=right)


def _predict_tree(node: RegTreeNode, X: np.ndarray) -> np.ndarray:
    if node.feat == -1:
        return np.full(X.shape[0], node.value, dtype=np.float64)
    out = np.empty(X.shape[0], dtype=np.float64)
    mask = X[:, node.feat] <= node.thresh
    if np.any(mask):
        out[mask] = _predict_tree(node.left, X[mask])
    if np.any(~mask):
        out[~mask] = _predict_tree(node.right, X[~mask])
    return out


class AdaBoostClassifier:
    """Freund & Schapire (1997) Discrete AdaBoost with weighted decision stumps."""

    def __init__(self, n_estimators: int = 50):
        self.n_estimators = n_estimators
        self.stumps: List[Tuple[int, float, int, float]] = []

    def fit(self, X: np.ndarray, y: np.ndarray):
        n, d = X.shape
        y_pm = np.where(y > 0, 1.0, -1.0)
        w = np.full(n, 1.0 / n, dtype=np.float64)
        self.stumps = []

        for _ in range(self.n_estimators):
            best_err = 1.0
            best_stump = (0, 0.0, 1)
            for f in range(d):
                order = np.argsort(X[:, f])
                xf = X[order, f]
                yf = y_pm[order]
                wf = w[order]
                # Prefix weight of y=+1 and y=-1
                w_pos_total = float(np.sum(wf[yf == 1.0]))
                w_neg_total = 1.0 - w_pos_total
                w_pos_cum = np.cumsum(wf * (yf == 1.0))
                w_neg_cum = np.cumsum(wf * (yf == -1.0))
                valid = xf[:-1] < xf[1:]
                if not np.any(valid):
                    continue
                # Polarity +1: left -> -1, right -> +1; err = w_pos_left + w_neg_right
                err_pos = w_pos_cum[:-1] + (w_neg_total - w_neg_cum[:-1])
                err_neg = 1.0 - err_pos
                e_min = np.minimum(err_pos, err_neg)
                e_min_v = np.where(valid, e_min, 2.0)
                idx = int(np.argmin(e_min_v))
                if e_min_v[idx] < best_err:
                    best_err = float(e_min_v[idx])
                    pol = 1 if err_pos[idx] <= err_neg[idx] else -1
                    thresh = 0.5 * (xf[idx] + xf[idx + 1])
                    best_stump = (f, thresh, pol)

            err = np.clip(best_err, 1e-6, 1.0 - 1e-6)
            alpha = 0.5 * np.log((1.0 - err) / err)
            f, thresh, pol = best_stump
            pred = np.where(X[:, f] <= thresh, -pol, pol)
            w *= np.exp(-alpha * y_pm * pred)
            w /= np.sum(w)
            self.stumps.append((f, thresh, pol, float(alpha)))
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        score = np.zeros(X.shape[0], dtype=np.float64)
        for f, thresh, pol, alpha in self.stumps:
            pred = np.where(X[:, f] <= thresh, -pol, pol)
            score += alpha * pred
        return _sigmoid(2.0 * score)


class ExactGBDTClassifier:
    """Friedman (2001) second-order log-loss GBDT with exact split finding."""

    def __init__(self, n_estimators: int = 45, max_depth: int = 2, lr: float = 0.15, lam: float = 1.0):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.lr = lr
        self.lam = lam
        self.init_log_odds = 0.0
        self.trees: List[RegTreeNode] = []

    def fit(self, X: np.ndarray, y: np.ndarray):
        p0 = np.clip(float(np.mean(y)), 1e-5, 1.0 - 1e-5)
        self.init_log_odds = float(np.log(p0 / (1.0 - p0)))
        F = np.full(X.shape[0], self.init_log_odds, dtype=np.float64)
        self.trees = []
        for _ in range(self.n_estimators):
            p = _sigmoid(F)
            g = p - y
            h = np.maximum(p * (1.0 - p), 1e-6)
            tree = _fit_reg_tree_exact(X, g, h, 0, self.max_depth, self.lam)
            F += self.lr * _predict_tree(tree, X)
            self.trees.append(tree)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        F = np.full(X.shape[0], self.init_log_odds, dtype=np.float64)
        for tree in self.trees:
            F += self.lr * _predict_tree(tree, X)
        return _sigmoid(F)


class HistogramGBDTClassifier:
    """Histogram-binned second-order GBDT (LightGBM / HistGBDT style)."""

    def __init__(self, n_estimators: int = 45, max_depth: int = 2, lr: float = 0.15, n_bins: int = 32, lam: float = 1.0):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.lr = lr
        self.n_bins = n_bins
        self.lam = lam
        self.init_log_odds = 0.0
        self.trees: List[RegTreeNode] = []

    def fit(self, X: np.ndarray, y: np.ndarray):
        n, d = X.shape
        bin_edges = []
        X_bins = np.empty((n, d), dtype=np.int32)
        qs = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
        for f in range(d):
            edges = np.unique(np.quantile(X[:, f], qs))
            if len(edges) == 0:
                edges = np.array([float(X[0, f])])
            bin_edges.append(edges)
            X_bins[:, f] = np.searchsorted(edges, X[:, f], side="right")

        p0 = np.clip(float(np.mean(y)), 1e-5, 1.0 - 1e-5)
        self.init_log_odds = float(np.log(p0 / (1.0 - p0)))
        F = np.full(n, self.init_log_odds, dtype=np.float64)
        self.trees = []
        for _ in range(self.n_estimators):
            p = _sigmoid(F)
            g = p - y
            h = np.maximum(p * (1.0 - p), 1e-6)
            tree = _fit_reg_tree_hist(X_bins, bin_edges, g, h, 0, self.max_depth, self.n_bins, self.lam)
            F += self.lr * _predict_tree(tree, X)
            self.trees.append(tree)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        F = np.full(X.shape[0], self.init_log_odds, dtype=np.float64)
        for tree in self.trees:
            F += self.lr * _predict_tree(tree, X)
        return _sigmoid(F)


class BaggedTreesClassifier:
    """Bootstrap-aggregated depth-3 trees baseline."""

    def __init__(self, n_estimators: int = 30, max_depth: int = 3, seed: int = 0):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.seed = seed
        self.trees: List[RegTreeNode] = []

    def fit(self, X: np.ndarray, y: np.ndarray):
        rng = np.random.default_rng(self.seed)
        n = X.shape[0]
        self.trees = []
        for _ in range(self.n_estimators):
            idx = rng.integers(0, n, size=n)
            # Squared error tree on binary target y in {0, 1}: g = -y, h = 1 -> leaf = mean(y)
            g = -y[idx].astype(np.float64)
            h = np.ones(n, dtype=np.float64)
            tree = _fit_reg_tree_exact(X[idx], g, h, 0, self.max_depth, lam=1e-6)
            self.trees.append(tree)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        preds = np.mean([_predict_tree(t, X) for t in self.trees], axis=0)
        return np.clip(preds, 1e-6, 1.0 - 1e-6)


def generate_dataset(name: str, n_train: int = 360, n_test: int = 240, seed: int = 0):
    rng = np.random.default_rng(seed)
    n = n_train + n_test
    if name == "checkerboard_xor":
        X = rng.uniform(-2.0, 2.0, (n, 8))
        signal = 2.0 * ((X[:, 0] - 0.35) * (X[:, 1] + 0.35)) + 0.35 * X[:, 2]
        y = (signal + rng.normal(0, 0.25, n) > 0).astype(np.int64)
    elif name == "label_noise_15pct":
        X = rng.normal(0, 1.0, (n, 8))
        logit = 1.6 * X[:, 0] - 1.4 * X[:, 1] + 0.9 * X[:, 0] * X[:, 1]
        y_clean = (rng.random(n) < _sigmoid(logit)).astype(np.int64)
        y = y_clean.copy()
        flip = rng.random(n_train) < 0.15
        y[:n_train] = np.where(flip, 1 - y[:n_train], y[:n_train])
    elif name == "imbalanced_10to1":
        X = rng.normal(0, 1.0, (n, 10))
        score = 1.2 * X[:, 0] + 1.1 * X[:, 1] * X[:, 2] - 2.3
        y = (score + rng.normal(0, 0.5, n) > 0).astype(np.int64)
    elif name == "sparse_highdim":
        X = rng.normal(0, 1.0, (n, 24))
        score = 1.3 * X[:, 0] * X[:, 1] - 1.1 * np.abs(X[:, 2]) + 1.2 * X[:, 3]
        y = (score + rng.normal(0, 0.45, n) > 0).astype(np.int64)
    else:
        raise ValueError(f"Unknown dataset: {name}")
    return X[:n_train], y[:n_train], X[n_train:], y[n_train:]
