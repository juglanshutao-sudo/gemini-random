"""Support Vector Machine trained via Platt's SMO V2 (error cache, 2nd-choice heuristic, convergence metadata)."""
from __future__ import annotations
import numpy as np


def compute_kernel(X1: np.ndarray, X2: np.ndarray, kernel: str = "rbf", gamma: float = 0.5, degree: int = 3) -> np.ndarray:
    if kernel == "linear":
        return X1 @ X2.T
    if kernel == "poly":
        return (X1 @ X2.T + 1.0) ** degree
    sq1 = np.sum(X1 * X1, axis=1, keepdims=True)
    sq2 = np.sum(X2 * X2, axis=1, keepdims=True)
    d2 = np.maximum(sq1 + sq2.T - 2.0 * (X1 @ X2.T), 0.0)
    return np.exp(-gamma * d2)


class SMOSVM:
    def __init__(self, C: float = 1.0, kernel: str = "rbf", gamma: float = 0.5, tol: float = 1e-3, max_passes: int = 30, seed: int = 0):
        self.C = C
        self.kernel = kernel
        self.gamma = gamma
        self.tol = tol
        self.max_passes = max_passes
        self.seed = seed
        self.alpha = None
        self.b = 0.0
        self.X_sv = None
        self.y_sv = None
        self.alpha_sv = None
        self.classes_ = None
        self.converged_ = False
        self.n_passes_ = 0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "SMOSVM":
        X = np.asarray(X, dtype=float)
        y_raw = np.asarray(y)
        uniq = np.unique(y_raw)
        if len(uniq) != 2:
            raise ValueError("SMOSVM requires exactly 2 distinct classes.")
        self.classes_ = uniq
        y_pm = np.where(y_raw == uniq[1], 1.0, -1.0)
        n = X.shape[0]
        K = compute_kernel(X, X, self.kernel, self.gamma)
        alpha = np.zeros(n, dtype=float)
        b = 0.0
        E = -y_pm.copy()  # Error cache: f(x_i) - y_i (initially 0 - y_i)
        rng = np.random.default_rng(self.seed)
        passes = 0
        total_iters = 0

        while passes < self.max_passes and total_iters < self.max_passes * 12:
            total_iters += 1
            num_changed = 0
            for i in range(n):
                Ei = E[i]
                if (y_pm[i] * Ei < -self.tol and alpha[i] < self.C) or (y_pm[i] * Ei > self.tol and alpha[i] > 0.0):
                    # Platt 2nd-choice heuristic: pick j maximizing |Ei - Ej|
                    diffs = np.abs(Ei - E)
                    diffs[i] = -1.0
                    j = int(np.argmax(diffs))
                    if diffs[j] <= 1e-12:
                        j = int(rng.integers(0, n - 1))
                        if j >= i:
                            j += 1
                    Ej = E[j]
                    ai_old, aj_old = alpha[i], alpha[j]
                    if y_pm[i] != y_pm[j]:
                        L = max(0.0, aj_old - ai_old)
                        H = min(self.C, self.C + aj_old - ai_old)
                    else:
                        L = max(0.0, ai_old + aj_old - self.C)
                        H = min(self.C, ai_old + aj_old)
                    if abs(L - H) < 1e-12:
                        continue
                    eta = 2.0 * K[i, j] - K[i, i] - K[j, j]
                    if eta >= 0.0:
                        continue
                    alpha[j] = np.clip(aj_old - y_pm[j] * (Ei - Ej) / eta, L, H)
                    if abs(alpha[j] - aj_old) < 1e-5:
                        continue
                    alpha[i] = ai_old + y_pm[i] * y_pm[j] * (aj_old - alpha[j])
                    b1 = b - Ei - y_pm[i] * (alpha[i] - ai_old) * K[i, i] - y_pm[j] * (alpha[j] - aj_old) * K[i, j]
                    b2 = b - Ej - y_pm[i] * (alpha[i] - ai_old) * K[i, j] - y_pm[j] * (alpha[j] - aj_old) * K[j, j]
                    if 0.0 < alpha[i] < self.C:
                        b_new = b1
                    elif 0.0 < alpha[j] < self.C:
                        b_new = b2
                    else:
                        b_new = 0.5 * (b1 + b2)
                    # Incremental O(n) error cache update
                    E += (alpha[i] - ai_old) * y_pm[i] * K[:, i] + (alpha[j] - aj_old) * y_pm[j] * K[:, j] + (b_new - b)
                    b = b_new
                    num_changed += 1
            passes = passes + 1 if num_changed == 0 else 0

        self.converged_ = (passes >= self.max_passes)
        self.n_passes_ = total_iters
        self.alpha = alpha
        self.b = b
        sv = alpha > 1e-5
        self.X_sv = X[sv]
        self.y_sv = y_pm[sv]
        self.alpha_sv = alpha[sv]
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        K = compute_kernel(np.asarray(X, dtype=float), self.X_sv, self.kernel, self.gamma)
        return (K @ (self.alpha_sv * self.y_sv)) + self.b

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.where(self.decision_function(X) >= 0.0, self.classes_[1], self.classes_[0])
