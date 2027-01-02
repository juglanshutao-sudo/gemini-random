"""Boosting algorithms from scratch: AdaBoost (depth-1/2), Exact GBDT, Histogram GBDT (fixed boundary parity), Bagged Trees."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Tuple
import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-z))


def roc_auc_score_binary(y_true: np.ndarray, y_score: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=int)
    s = np.asarray(y_score, dtype=float)
    pos = s[y == 1]
    neg = s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    diff = pos[:, None] - neg[None, :]
    return float(np.mean((diff > 0).astype(float) + 0.5 * (diff == 0).astype(float)))


def pr_auc_score_binary(y_true: np.ndarray, y_score: np.ndarray) -> float:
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


def log_loss_binary(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    y = np.asarray(y_true, dtype=float)
    p = np.clip(np.asarray(y_prob, dtype=float), 1e-7, 1.0 - 1e-7)
    return float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))


@dataclass
class RegNode:
    is_leaf: bool
    value: float = 0.0
    feat: int = -1
    thresh: float = 0.0
    left: Optional["RegNode"] = None
    right: Optional["RegNode"] = None


def _fit_reg_tree_exact(
    X: np.ndarray, g: np.ndarray, h: np.ndarray, depth: int, max_depth: int, lam: float = 1.0, min_samples_leaf: int = 4
) -> RegNode:
    n, d = X.shape
    G = float(np.sum(g))
    H = float(np.sum(h))
    leaf_val = -G / (H + lam)
    if depth >= max_depth or n < 2 * min_samples_leaf:
        return RegNode(is_leaf=True, value=leaf_val)

    best_gain = 1e-9
    best_feat = -1
    best_thresh = 0.0
    base_score = (G * G) / (H + lam)

    for f in range(d):
        order = np.argsort(X[:, f])
        xf = X[order, f]
        gf = g[order]
        hf = h[order]
        gl = np.cumsum(gf)
        hl = np.cumsum(hf)
        valid = np.where(xf[:-1] < xf[1:])[0]
        valid = valid[(valid + 1 >= min_samples_leaf) & (n - (valid + 1) >= min_samples_leaf)]
        if len(valid) == 0:
            continue
        gl_v = gl[valid]
        hl_v = hl[valid]
        gr_v = G - gl_v
        hr_v = H - hl_v
        gains = (gl_v * gl_v) / (hl_v + lam) + (gr_v * gr_v) / (hr_v + lam) - base_score
        idx = int(np.argmax(gains))
        if gains[idx] > best_gain:
            best_gain = float(gains[idx])
            best_feat = f
            pos = int(valid[idx])
            best_thresh = float(xf[pos] + 0.5 * (xf[pos + 1] - xf[pos]))

    if best_feat == -1:
        return RegNode(is_leaf=True, value=leaf_val)
    left_mask = X[:, best_feat] <= best_thresh
    if not np.any(left_mask) or np.all(left_mask):
        return RegNode(is_leaf=True, value=leaf_val)
    return RegNode(
        is_leaf=False,
        feat=best_feat,
        thresh=best_thresh,
        left=_fit_reg_tree_exact(X[left_mask], g[left_mask], h[left_mask], depth + 1, max_depth, lam, min_samples_leaf),
        right=_fit_reg_tree_exact(X[~left_mask], g[~left_mask], h[~left_mask], depth + 1, max_depth, lam, min_samples_leaf),
    )


def _fit_reg_tree_hist(
    X_bins: np.ndarray, bin_edges: List[np.ndarray], g: np.ndarray, h: np.ndarray,
    depth: int, max_depth: int, n_bins: int, lam: float = 1.0, min_samples_leaf: int = 4
) -> RegNode:
    n, d = X_bins.shape
    G = float(np.sum(g))
    H = float(np.sum(h))
    leaf_val = -G / (H + lam)
    if depth >= max_depth or n < 2 * min_samples_leaf:
        return RegNode(is_leaf=True, value=leaf_val)

    best_gain = 1e-9
    best_feat = -1
    best_bin = -1
    base_score = (G * G) / (H + lam)

    for f in range(d):
        bf = X_bins[:, f]
        nb = len(bin_edges[f]) + 1
        g_hist = np.bincount(bf, weights=g, minlength=nb)
        h_hist = np.bincount(bf, weights=h, minlength=nb)
        c_hist = np.bincount(bf, minlength=nb)
        gl = np.cumsum(g_hist)[:-1]
        hl = np.cumsum(h_hist)[:-1]
        cl = np.cumsum(c_hist)[:-1]
        valid = np.where((cl >= min_samples_leaf) & (n - cl >= min_samples_leaf))[0]
        if len(valid) == 0:
            continue
        gl_v = gl[valid]
        hl_v = hl[valid]
        gr_v = G - gl_v
        hr_v = H - hl_v
        gains = (gl_v * gl_v) / (hl_v + lam) + (gr_v * gr_v) / (hr_v + lam) - base_score
        idx = int(np.argmax(gains))
        if gains[idx] > best_gain:
            best_gain = float(gains[idx])
            best_feat = f
            best_bin = int(valid[idx])

    if best_feat == -1:
        return RegNode(is_leaf=True, value=leaf_val)
    left_mask = X_bins[:, best_feat] <= best_bin
    if not np.any(left_mask) or np.all(left_mask):
        return RegNode(is_leaf=True, value=leaf_val)
    edges = bin_edges[best_feat]
    thresh = float(edges[min(best_bin, len(edges) - 1)]) if len(edges) > 0 else 0.0
    return RegNode(
        is_leaf=False,
        feat=best_feat,
        thresh=thresh,
        left=_fit_reg_tree_hist(X_bins[left_mask], bin_edges, g[left_mask], h[left_mask], depth + 1, max_depth, n_bins, lam, min_samples_leaf),
        right=_fit_reg_tree_hist(X_bins[~left_mask], bin_edges, g[~left_mask], h[~left_mask], depth + 1, max_depth, n_bins, lam, min_samples_leaf),
    )


def _predict_tree(node: RegNode, X: np.ndarray) -> np.ndarray:
    if node.is_leaf:
        return np.full(X.shape[0], node.value, dtype=float)
    out = np.empty(X.shape[0], dtype=float)
    left_mask = X[:, node.feat] <= node.thresh
    if np.any(left_mask):
        out[left_mask] = _predict_tree(node.left, X[left_mask])
    if np.any(~left_mask):
        out[~left_mask] = _predict_tree(node.right, X[~left_mask])
    return out


class AdaBoostClassifier:
    """Discrete AdaBoost with weighted decision stumps (early-stops on degenerate features)."""
    def __init__(self, n_estimators: int = 45):
        self.n_estimators = n_estimators
        self.stumps: List[Tuple[int, float, int, float]] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> "AdaBoostClassifier":
        n, d = X.shape
        y_pm = np.where(y > 0, 1.0, -1.0)
        w = np.full(n, 1.0 / n, dtype=float)
        self.stumps = []
        for _ in range(self.n_estimators):
            best_err = 1.0
            best_stump = None
            for f in range(d):
                order = np.argsort(X[:, f])
                xf = X[order, f]
                yf = y_pm[order]
                wf = w[order]
                w_pos_total = float(np.sum(wf[yf == 1.0]))
                w_neg_total = float(np.sum(wf[yf == -1.0]))
                w_pos_cum = np.cumsum(np.where(yf == 1.0, wf, 0.0))
                w_neg_cum = np.cumsum(np.where(yf == -1.0, wf, 0.0))
                valid = np.where(xf[:-1] < xf[1:])[0]
                if len(valid) == 0:
                    continue
                err_pos = w_pos_cum[valid] + (w_neg_total - w_neg_cum[valid])
                err_neg = w_neg_cum[valid] + (w_pos_total - w_pos_cum[valid])
                i_p = int(np.argmin(err_pos))
                if err_pos[i_p] < best_err:
                    best_err = float(err_pos[i_p])
                    pos = int(valid[i_p])
                    best_stump = (f, float(xf[pos] + 0.5 * (xf[pos + 1] - xf[pos])), 1)
                i_n = int(np.argmin(err_neg))
                if err_neg[i_n] < best_err:
                    best_err = float(err_neg[i_n])
                    pos = int(valid[i_n])
                    best_stump = (f, float(xf[pos] + 0.5 * (xf[pos + 1] - xf[pos])), -1)
            if best_stump is None or best_err >= 0.5 - 1e-12:
                break
            err = max(best_err, 1e-6)
            alpha = 0.5 * float(np.log((1.0 - err) / err))
            f, thr, pol = best_stump
            pred = np.where(X[:, f] <= thr, -pol, pol).astype(float)
            w *= np.exp(-alpha * y_pm * pred)
            w /= np.sum(w)
            self.stumps.append((f, thr, pol, alpha))
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        score = np.zeros(X.shape[0], dtype=float)
        for f, thr, pol, alpha in self.stumps:
            pred = np.where(X[:, f] <= thr, -pol, pol).astype(float)
            score += alpha * pred
        return _sigmoid(2.0 * score)


class ExactGBDTClassifier:
    """Gradient Boosted Decision Trees with exact sorted split search (log-loss)."""
    def __init__(self, n_estimators: int = 45, learning_rate: float = 0.15, max_depth: int = 2, lam: float = 1.0):
        self.n_estimators = n_estimators
        self.lr = learning_rate
        self.max_depth = max_depth
        self.lam = lam
        self.init_logit = 0.0
        self.trees: List[RegNode] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> "ExactGBDTClassifier":
        p0 = float(np.clip(np.mean(y), 1e-4, 1.0 - 1e-4))
        self.init_logit = float(np.log(p0 / (1.0 - p0)))
        F = np.full(X.shape[0], self.init_logit, dtype=float)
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
        F = np.full(X.shape[0], self.init_logit, dtype=float)
        for tree in self.trees:
            F += self.lr * _predict_tree(tree, X)
        return _sigmoid(F)


class HistogramGBDTClassifier:
    """Histogram-binned GBDT using side='left' so X_bins <= b <=> X <= edges[b] identically in fit and predict."""
    def __init__(self, n_estimators: int = 45, learning_rate: float = 0.15, max_depth: int = 2, n_bins: int = 32, lam: float = 1.0):
        self.n_estimators = n_estimators
        self.lr = learning_rate
        self.max_depth = max_depth
        self.n_bins = n_bins
        self.lam = lam
        self.init_logit = 0.0
        self.trees: List[RegNode] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> "HistogramGBDTClassifier":
        n, d = X.shape
        bin_edges: List[np.ndarray] = []
        X_bins = np.zeros((n, d), dtype=np.int32)
        qs = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
        for f in range(d):
            edges = np.unique(np.quantile(X[:, f], qs))
            bin_edges.append(edges)
            # side='left': idx is first position where edges[idx] >= x => idx <= b iff x <= edges[b]
            X_bins[:, f] = np.searchsorted(edges, X[:, f], side="left")

        p0 = float(np.clip(np.mean(y), 1e-4, 1.0 - 1e-4))
        self.init_logit = float(np.log(p0 / (1.0 - p0)))
        F = np.full(n, self.init_logit, dtype=float)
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
        F = np.full(X.shape[0], self.init_logit, dtype=float)
        for tree in self.trees:
            F += self.lr * _predict_tree(tree, X)
        return _sigmoid(F)


class BaggedTreesClassifier:
    """Bootstrap-aggregated depth-matched trees (variance-reduction baseline)."""
    def __init__(self, n_estimators: int = 45, max_depth: int = 2, seed: int = 0):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.seed = seed
        self.trees: List[RegNode] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> "BaggedTreesClassifier":
        rng = np.random.default_rng(self.seed)
        n = X.shape[0]
        self.trees = []
        for _ in range(self.n_estimators):
            idx = rng.integers(0, n, size=n)
            Xb = X[idx]
            yb = y[idx].astype(float)
            tree = _fit_reg_tree_exact(Xb, -yb, np.ones_like(yb), 0, self.max_depth, lam=1e-6)
            self.trees.append(tree)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        preds = np.mean([_predict_tree(t, X) for t in self.trees], axis=0)
        return np.clip(preds, 1e-6, 1.0 - 1e-6)


def generate_regime(name: str, seed: int, n_train: int = 480, n_test: int = 320):
    rng = np.random.default_rng(seed)
    n = n_train + n_test
    d = 24 if name == "high_dim_sparse" else 6
    X = rng.normal(0.0, 1.0, size=(n, d))
    if name == "checkerboard_xor":
        signal = 2.0 * ((X[:, 0] - 0.35) * (X[:, 1] + 0.35)) + 0.35 * X[:, 2]
        probs = _sigmoid(2.4 * signal)
        y = (rng.random(n) < probs).astype(int)
    elif name == "label_noise_15pct":
        signal = 1.3 * X[:, 0] - 1.1 * X[:, 1] + 0.7 * X[:, 0] * X[:, 1]
        y_clean = (signal > 0.0).astype(int)
        y = y_clean.copy()
        flip = rng.random(n_train) < 0.15
        y[:n_train] = np.where(flip, 1 - y[:n_train], y[:n_train])
        return X[:n_train], y[:n_train], X[n_train:], y_clean[n_train:]
    elif name == "imbalanced_10to1":
        signal = 1.4 * X[:, 0] + 1.1 * X[:, 1] - 0.8 * X[:, 2] - 2.35
        probs = _sigmoid(signal)
        y = (rng.random(n) < probs).astype(int)
    else:  # high_dim_sparse
        signal = 1.5 * X[:, 0] - 1.2 * X[:, 1] + 1.0 * (X[:, 2] * X[:, 3])
        probs = _sigmoid(1.5 * signal)
        y = (rng.random(n) < probs).astype(int)
    return X[:n_train], y[:n_train], X[n_train:], y[n_train:]
