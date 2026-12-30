"""Naive Bayes V2: Multinomial, Bernoulli, and Complement Naive Bayes with Laplace/Lidstone smoothing."""
import numpy as np

class MultinomialNB:
    def __init__(self, alpha: float = 1.0):
        if alpha <= 0:
            raise ValueError("alpha must be > 0")
        self.alpha = float(alpha)

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.classes_ = np.unique(y)
        n_c, n_f = len(self.classes_), X.shape[1]
        self.log_prior_ = np.zeros(n_c)
        self.feature_log_prob_ = np.zeros((n_c, n_f))
        for i, c in enumerate(self.classes_):
            Xc = X[y == c]
            self.log_prior_[i] = np.log(len(Xc) / len(X))
            fc = Xc.sum(axis=0) + self.alpha
            self.feature_log_prob_[i] = np.log(fc / fc.sum())
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        jll = X @ self.feature_log_prob_.T + self.log_prior_
        return self.classes_[np.argmax(jll, axis=1)]

class BernoulliNB:
    def __init__(self, alpha: float = 1.0):
        if alpha <= 0:
            raise ValueError("alpha must be > 0")
        self.alpha = float(alpha)

    def fit(self, X: np.ndarray, y: np.ndarray):
        Xb = (X > 0).astype(float)
        self.classes_ = np.unique(y)
        n_c, n_f = len(self.classes_), X.shape[1]
        self.log_prior_ = np.zeros(n_c)
        self.feature_prob_ = np.zeros((n_c, n_f))
        for i, c in enumerate(self.classes_):
            Xc = Xb[y == c]
            self.log_prior_[i] = np.log(len(Xc) / len(X))
            self.feature_prob_[i] = (Xc.sum(axis=0) + self.alpha) / (len(Xc) + 2.0 * self.alpha)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xb = (X > 0).astype(float)
        jll = Xb @ np.log(self.feature_prob_).T + (1.0 - Xb) @ np.log(1.0 - self.feature_prob_).T + self.log_prior_
        return self.classes_[np.argmax(jll, axis=1)]

class ComplementNB:
    """Rennie et al. (2003) Complement Naive Bayes (L1-normalized weights)."""
    def __init__(self, alpha: float = 1.0):
        if alpha <= 0:
            raise ValueError("alpha must be > 0")
        self.alpha = float(alpha)

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.classes_ = np.unique(y)
        n_c, n_f = len(self.classes_), X.shape[1]
        total = X.sum(axis=0)
        self.coef_ = np.zeros((n_c, n_f))
        for i, c in enumerate(self.classes_):
            comp = total - X[y == c].sum(axis=0) + self.alpha
            w = np.log(comp / comp.sum())
            self.coef_[i] = -w / np.maximum(np.sum(np.abs(w)), 1e-12)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.classes_[np.argmax(X @ self.coef_.T, axis=1)]
