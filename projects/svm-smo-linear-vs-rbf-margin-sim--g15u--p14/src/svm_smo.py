"""From-scratch Platt SMO dual SVM solver supporting Linear, Polynomial, and RBF kernels."""

from typing import Tuple
import numpy as np


def compute_kernel(X1: np.ndarray, X2: np.ndarray, kernel: str = "rbf", gamma: float = 1.0, degree: int = 3) -> np.ndarray:
    if kernel == "linear":
        return X1 @ X2.T
    if kernel == "poly":
        return (X1 @ X2.T + 1.0) ** degree
    if kernel == "rbf":
        s1 = np.sum(X1 * X1, axis=1, keepdims=True)
        s2 = np.sum(X2 * X2, axis=1, keepdims=True)
        D2 = np.maximum(s1 + s2.T - 2.0 * (X1 @ X2.T), 0.0)
        return np.exp(-gamma * D2)
    raise ValueError(f"Unknown kernel: {kernel}")


class SMOSVM:
    """Simplified Platt (1998) Sequential Minimal Optimization dual soft-margin SVM."""

    def __init__(self, C: float = 1.0, kernel: str = "rbf", gamma: float = 1.0, degree: int = 3, tol: float = 1e-3, max_passes: int = 30, seed: int = 0):
        self.C = C
        self.kernel = kernel
        self.gamma = gamma
        self.degree = degree
        self.tol = tol
        self.max_passes = max_passes
        self.seed = seed
        self.alphas = None
        self.b = 0.0
        self.X_sv = None
        self.y_sv = None
        self.alpha_sv = None

    def fit(self, X: np.ndarray, y: np.ndarray):
        X = np.asarray(X, dtype=np.float64)
        y_pm = np.where(np.asarray(y) > 0, 1.0, -1.0)
        n = X.shape[0]
        if len(np.unique(y_pm)) < 2:
            raise ValueError("SVM requires at least two classes.")
        K = compute_kernel(X, X, self.kernel, self.gamma, self.degree)
        alphas = np.zeros(n, dtype=np.float64)
        b = 0.0
        rng = np.random.default_rng(self.seed)
        passes = 0

        while passes < self.max_passes:
            num_changed = 0
            for i in range(n):
                Ei = float(np.sum(alphas * y_pm * K[:, i]) + b - y_pm[i])
                if (y_pm[i] * Ei < -self.tol and alphas[i] < self.C) or (y_pm[i] * Ei > self.tol and alphas[i] > 0.0):
                    j = int(rng.integers(0, n - 1))
                    if j >= i:
                        j += 1
                    Ej = float(np.sum(alphas * y_pm * K[:, j]) + b - y_pm[j])
                    ai_old, aj_old = alphas[i], alphas[j]
                    if y_pm[i] != y_pm[j]:
                        L = max(0.0, aj_old - ai_old)
                        H = min(self.C, self.C + aj_old - ai_old)
                    else:
                        L = max(0.0, ai_old + aj_old - self.C)
                        H = min(self.C, ai_old + aj_old)
                    if L >= H:
                        continue
                    eta = 2.0 * K[i, j] - K[i, i] - K[j, j]
                    if eta >= 0.0:
                        continue
                    alphas[j] = np.clip(aj_old - y_pm[j] * (Ei - Ej) / eta, L, H)
                    if abs(alphas[j] - aj_old) < 1e-5:
                        continue
                    alphas[i] = ai_old + y_pm[i] * y_pm[j] * (aj_old - alphas[j])
                    b1 = b - Ei - y_pm[i] * (alphas[i] - ai_old) * K[i, i] - y_pm[j] * (alphas[j] - aj_old) * K[i, j]
                    b2 = b - Ej - y_pm[i] * (alphas[i] - ai_old) * K[i, j] - y_pm[j] * (alphas[j] - aj_old) * K[j, j]
                    if 0.0 < alphas[i] < self.C:
                        b = b1
                    elif 0.0 < alphas[j] < self.C:
                        b = b2
                    else:
                        b = 0.5 * (b1 + b2)
                    num_changed += 1
            passes = 0 if num_changed > 0 else passes + 1

        self.alphas = alphas
        self.b = b
        sv = alphas > 1e-6
        self.X_sv = X[sv]
        self.y_sv = y_pm[sv]
        self.alpha_sv = alphas[sv]
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        K = compute_kernel(np.asarray(X, dtype=np.float64), self.X_sv, self.kernel, self.gamma, self.degree)
        return K @ (self.alpha_sv * self.y_sv) + self.b

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.decision_function(X) >= 0.0).astype(np.int64)
