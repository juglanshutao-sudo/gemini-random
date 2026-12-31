"""Exact SVD-CCA and Regularized Ridge-CCA Multi-View Projection Engine."""
from __future__ import annotations
import numpy as np


class RegularizedCCA:
    def __init__(self, n_components: int = 2, reg_x: float = 1e-4, reg_y: float = 1e-4):
        if n_components < 1:
            raise ValueError("n_components must be >= 1")
        self.n_components = n_components
        self.reg_x = reg_x
        self.reg_y = reg_y

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "RegularizedCCA":
        X = np.asarray(X, dtype=np.float64)
        Y = np.asarray(Y, dtype=np.float64)
        n, px = X.shape
        py = Y.shape[1]
        self.x_mean_ = X.mean(axis=0)
        self.y_mean_ = Y.mean(axis=0)
        Xc = X - self.x_mean_
        Yc = Y - self.y_mean_
        denom = max(n - 1, 1)
        Cxx = (Xc.T @ Xc) / denom + self.reg_x * np.eye(px)
        Cyy = (Yc.T @ Yc) / denom + self.reg_y * np.eye(py)
        Cxy = (Xc.T @ Yc) / denom

        ex, Vx = np.linalg.eigh(Cxx)
        ey, Vy = np.linalg.eigh(Cyy)
        Cxx_inv_sqrt = Vx @ np.diag(1.0 / np.sqrt(np.maximum(ex, 1e-12))) @ Vx.T
        Cyy_inv_sqrt = Vy @ np.diag(1.0 / np.sqrt(np.maximum(ey, 1e-12))) @ Vy.T
        M = Cxx_inv_sqrt @ Cxy @ Cyy_inv_sqrt
        U, s, Vt = np.linalg.svd(M, full_matrices=False)
        k = min(self.n_components, len(s))
        self.correlations_ = np.clip(s[:k], 0.0, 1.0)
        self.wx_ = Cxx_inv_sqrt @ U[:, :k]
        self.wy_ = Cyy_inv_sqrt @ Vt[:k].T
        return self

    def transform(self, X: np.ndarray, Y: np.ndarray):
        U = (np.asarray(X, dtype=np.float64) - self.x_mean_) @ self.wx_
        V = (np.asarray(Y, dtype=np.float64) - self.y_mean_) @ self.wy_
        return U, V

    def canonical_correlations(self, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
        U, V = self.transform(X, Y)
        corrs = []
        for j in range(U.shape[1]):
            u, v = U[:, j] - U[:, j].mean(), V[:, j] - V[:, j].mean()
            den = float(np.linalg.norm(u) * np.linalg.norm(v))
            corrs.append(float(np.dot(u, v) / den) if den > 1e-15 else 0.0)
        return np.array(corrs)

    def wilks_lambda(self) -> float:
        return float(np.prod(1.0 - self.correlations_ ** 2))


def make_multiview_dataset(n: int = 200, px: int = 30, py: int = 25, seed: int = 0):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n, 2))
    Wx = rng.standard_normal((2, px))
    Wy = rng.standard_normal((2, py))
    X = z @ Wx + rng.standard_normal((n, px)) * 0.6
    Y = z @ Wy + rng.standard_normal((n, py)) * 0.6
    return X, Y
