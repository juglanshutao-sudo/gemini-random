#!/usr/bin/env python3
"""From-scratch Gaussian Naive Bayes, LDA, QDA, and L2 Logistic Regression with ECE calibration metrics (V2)."""

import json
import numpy as np


def _sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-z))


def _check_binary(y: np.ndarray):
    uniq = set(np.unique(y).tolist())
    if uniq != {0, 1}:
        raise ValueError(f"Expected binary labels {{0, 1}}, got {sorted(uniq)}.")


def expected_calibration_error(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))
    return float(ece)


def brier_and_logloss(y: np.ndarray, p: np.ndarray):
    p_clip = np.clip(p, 1e-12, 1.0 - 1e-12)
    brier = float(np.mean((p_clip - y) ** 2))
    ll = float(-np.mean(y * np.log(p_clip) + (1.0 - y) * np.log(1.0 - p_clip)))
    acc = float(np.mean((p_clip >= 0.5) == y))
    ece = expected_calibration_error(y, p_clip)
    return {"accuracy": round(acc, 4), "brier": round(brier, 4), "log_loss": round(ll, 4), "ece": round(ece, 4)}


class GaussianNB:
    def fit(self, X: np.ndarray, y: np.ndarray):
        _check_binary(y)
        self.priors = [float(np.mean(y == c)) for c in (0, 1)]
        self.means = [np.mean(X[y == c], axis=0) for c in (0, 1)]
        self.vars = [np.var(X[y == c], axis=0) + 1e-6 for c in (0, 1)]
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        logs = []
        for c in (0, 1):
            lp = np.log(self.priors[c] + 1e-12) - 0.5 * np.sum(
                np.log(2.0 * np.pi * self.vars[c]) + ((X - self.means[c]) ** 2) / self.vars[c], axis=1
            )
            logs.append(lp)
        return _sigmoid(logs[1] - logs[0])


class LDAClassifier:
    def fit(self, X: np.ndarray, y: np.ndarray, reg: float = 1e-5):
        _check_binary(y)
        n, d = X.shape
        self.priors = [float(np.mean(y == c)) for c in (0, 1)]
        self.means = [np.mean(X[y == c], axis=0) for c in (0, 1)]
        S = np.zeros((d, d))
        for c in (0, 1):
            Xc = X[y == c] - self.means[c]
            S += Xc.T @ Xc
        self.cov = S / max(n - 2, 1) + max(reg, 1e-8) * np.eye(d)
        self.inv_cov = np.linalg.pinv(self.cov)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        m0, m1 = self.means
        w = self.inv_cov @ (m1 - m0)
        b = -0.5 * (m1 @ self.inv_cov @ m1 - m0 @ self.inv_cov @ m0) + np.log((self.priors[1] + 1e-12) / (self.priors[0] + 1e-12))
        return _sigmoid(X @ w + b)


class QDAClassifier:
    def fit(self, X: np.ndarray, y: np.ndarray, reg: float = 1e-4):
        _check_binary(y)
        d = X.shape[1]
        self.priors = [float(np.mean(y == c)) for c in (0, 1)]
        self.means = [np.mean(X[y == c], axis=0) for c in (0, 1)]
        self.invs, self.logdets = [], []
        for c in (0, 1):
            Xc = X[y == c] - self.means[c]
            cov = (Xc.T @ Xc) / max(len(Xc) - 1, 1) + max(reg, 1e-6) * np.eye(d)
            _, ld = np.linalg.slogdet(cov)
            self.invs.append(np.linalg.pinv(cov))
            self.logdets.append(float(ld))
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        logs = []
        for c in (0, 1):
            diff = X - self.means[c]
            maha = np.sum((diff @ self.invs[c]) * diff, axis=1)
            logs.append(np.log(self.priors[c] + 1e-12) - 0.5 * (self.logdets[c] + maha))
        return _sigmoid(logs[1] - logs[0])


class LogisticRegressionIRLS:
    def __init__(self, lam: float = 0.05, max_iter: int = 35):
        self.lam = lam
        self.max_iter = max_iter

    def fit(self, X: np.ndarray, y: np.ndarray):
        _check_binary(y)
        n, d = X.shape
        Xa = np.hstack([np.ones((n, 1)), X])
        w = np.zeros(d + 1)
        reg = np.diag([0.0] + [self.lam] * d)
        for _ in range(self.max_iter):
            p = _sigmoid(Xa @ w)
            W = np.maximum(p * (1.0 - p), 1e-6)
            grad = Xa.T @ (p - y) + reg @ w
            H = (Xa.T * W) @ Xa + reg + 1e-6 * np.eye(d + 1)
            step = np.linalg.solve(H, grad)
            w -= step
            if np.linalg.norm(step) < 1e-7:
                break
        self.w = w
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        Xa = np.hstack([np.ones((X.shape[0], 1)), X])
        return _sigmoid(Xa @ self.w)


def demo():
    rng = np.random.default_rng(0)
    cov0 = np.array([[1.2, 0.9], [0.9, 1.2]])
    cov1 = np.array([[1.2, -0.9], [-0.9, 1.2]])
    X0 = rng.multivariate_normal([-0.8, 0.0], cov0, 250)
    X1 = rng.multivariate_normal([0.8, 0.0], cov1, 250)
    X = np.vstack([X0, X1])
    y = np.array([0] * 250 + [1] * 250)
    idx = rng.permutation(len(y))
    X_tr, y_tr, X_te, y_te = X[idx[:300]], y[idx[:300]], X[idx[300:]], y[idx[300:]]
    out = {}
    for name, clf in [("GaussianNB", GaussianNB()), ("LDA", LDAClassifier()), ("QDA", QDAClassifier()), ("LogReg_IRLS", LogisticRegressionIRLS())]:
        clf.fit(X_tr, y_tr)
        out[name] = brier_and_logloss(y_te, clf.predict_proba(X_te))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    demo()
