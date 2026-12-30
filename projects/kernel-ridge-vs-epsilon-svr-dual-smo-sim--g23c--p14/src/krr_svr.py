"""Kernel Ridge Regression (closed form) vs Epsilon-SVR (dual coordinate ascent)."""
import numpy as np

def rbf_kernel(X1: np.ndarray, X2: np.ndarray, gamma: float = 1.0) -> np.ndarray:
    sq = np.sum((X1[:, None, :] - X2[None, :, :]) ** 2, axis=2)
    return np.exp(-gamma * sq)

class KernelRidgeRegressor:
    def __init__(self, alpha: float = 0.1, gamma: float = 1.0):
        self.alpha = alpha; self.gamma = gamma
    def fit(self, X: np.ndarray, y: np.ndarray):
        self.X_ = np.asarray(X, dtype=float)
        K = rbf_kernel(self.X_, self.X_, self.gamma)
        self.dual_ = np.linalg.solve(K + self.alpha * np.eye(len(X)), y)
        return self
    def predict(self, X: np.ndarray) -> np.ndarray:
        return rbf_kernel(np.asarray(X, dtype=float), self.X_, self.gamma) @ self.dual_

class EpsilonSVR:
    """Dual coordinate ascent for L1 epsilon-insensitive SVR (beta = alpha - alpha* in [-C, C])."""
    def __init__(self, C: float = 5.0, eps: float = 0.1, gamma: float = 1.0, max_iter: int = 200):
        self.C = C; self.eps = eps; self.gamma = gamma; self.max_iter = max_iter
    def fit(self, X: np.ndarray, y: np.ndarray):
        self.X_ = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        n = len(y)
        K = rbf_kernel(self.X_, self.X_, self.gamma)
        beta = np.zeros(n)
        b = float(np.mean(y))
        for _ in range(self.max_iter):
            max_delta = 0.0
            for i in range(n):
                pred_i = float(K[i] @ beta + b)
                err = y[i] - pred_i
                kii = max(float(K[i, i]), 1e-12)
                # Soft-thresholded coordinate update for epsilon-tube
                target = beta[i] + err / kii
                if target > self.eps / kii:
                    new_b = min(self.C, target - self.eps / kii)
                elif target < -self.eps / kii:
                    new_b = max(-self.C, target + self.eps / kii)
                else:
                    new_b = 0.0
                max_delta = max(max_delta, abs(new_b - beta[i]))
                beta[i] = new_b
            b = float(np.median(y - K @ beta))
            if max_delta < 1e-5:
                break
        self.beta_ = beta; self.b_ = b
        self.support_fraction_ = float(np.mean(np.abs(beta) > 1e-6))
        return self
    def predict(self, X: np.ndarray) -> np.ndarray:
        return rbf_kernel(np.asarray(X, dtype=float), self.X_, self.gamma) @ self.beta_ + self.b_
