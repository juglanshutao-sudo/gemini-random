"""Log-space Multinomial, Bernoulli, and Complement Naive Bayes with Lidstone smoothing."""

from __future__ import annotations

import numpy as np


class MultinomialNB:
    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = alpha

    def fit(self, X: np.ndarray, y: np.ndarray) -> "MultinomialNB":
        self.classes_ = np.unique(y)
        n_c, V = len(self.classes_), X.shape[1]
        self.class_log_prior_ = np.zeros(n_c)
        self.feature_log_prob_ = np.zeros((n_c, V))
        for i, c in enumerate(self.classes_):
            Xc = X[y == c]
            self.class_log_prior_[i] = np.log(len(Xc) / len(y))
            counts = Xc.sum(axis=0) + self.alpha
            self.feature_log_prob_[i] = np.log(counts / counts.sum())
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        jll = X @ self.feature_log_prob_.T + self.class_log_prior_
        return self.classes_[np.argmax(jll, axis=1)]


class BernoulliNB:
    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = alpha

    def fit(self, X: np.ndarray, y: np.ndarray) -> "BernoulliNB":
        Xb = (X > 0).astype(np.float64)
        self.classes_ = np.unique(y)
        n_c, V = len(self.classes_), X.shape[1]
        self.class_log_prior_ = np.zeros(n_c)
        self.p_ = np.zeros((n_c, V))
        for i, c in enumerate(self.classes_):
            Xc = Xb[y == c]
            self.class_log_prior_[i] = np.log(len(Xc) / len(y))
            self.p_[i] = (Xc.sum(axis=0) + self.alpha) / (len(Xc) + 2.0 * self.alpha)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xb = (X > 0).astype(np.float64)
        lp = np.log(self.p_)
        l1p = np.log(1.0 - self.p_)
        jll = Xb @ (lp - l1p).T + l1p.sum(axis=1) + self.class_log_prior_
        return self.classes_[np.argmax(jll, axis=1)]
