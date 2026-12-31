from typing import Tuple
import numpy as np


class RegularizedCCA:
    def __init__(self, n_components: int = 2, reg_x: float = 1e-4, reg_y: float = 1e-4):
        if n_components < 1:
            raise ValueError("n_components must be >= 1.")
        if reg_x < 0.0 or reg_y < 0.0:
            raise ValueError("Regularization parameters reg_x and reg_y must be >= 0.")
        self.n_components = n_components
        self.reg_x = reg_x
        self.reg_y = reg_y
        self.effective_components_ = 0

    def _inv_sqrt_psd(self, C: np.ndarray, reg: float) -> np.ndarray:
        vals, vecs = np.linalg.eigh(C)
        tol = 1e-10 * max(float(np.max(vals)), 1.0)
        if reg == 0.0:
            inv_s = np.where(vals > tol, 1.0 / np.sqrt(np.maximum(vals, tol)), 0.0)
        else:
            inv_s = 1.0 / np.sqrt(np.maximum(vals, 1e-12))
        return vecs @ np.diag(inv_s) @ vecs.T

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "RegularizedCCA":
        X = np.asarray(X, dtype=np.float64)
        Y = np.asarray(Y, dtype=np.float64)
        if X.ndim != 2 or Y.ndim != 2:
            raise ValueError("X and Y must be 2D arrays.")
        if X.shape[0] != Y.shape[0] or X.shape[0] < 2:
            raise ValueError("X and Y must have matching sample counts >= 2.")
        if not (np.all(np.isfinite(X)) and np.all(np.isfinite(Y))):
            raise ValueError("X and Y must contain only finite values.")
        self.x_mean_ = X.mean(axis=0)
        self.y_mean_ = Y.mean(axis=0)
        Xc = X - self.x_mean_
        Yc = Y - self.y_mean_
        n = X.shape[0]
        Cxx = (Xc.T @ Xc) / max(n - 1, 1) + self.reg_x * np.eye(X.shape[1])
        Cyy = (Yc.T @ Yc) / max(n - 1, 1) + self.reg_y * np.eye(Y.shape[1])
        Cxy = (Xc.T @ Yc) / max(n - 1, 1)

        Cxx_inv_sqrt = self._inv_sqrt_psd(Cxx, self.reg_x)
        Cyy_inv_sqrt = self._inv_sqrt_psd(Cyy, self.reg_y)

        K = Cxx_inv_sqrt @ Cxy @ Cyy_inv_sqrt
        U, s, Vt = np.linalg.svd(K, full_matrices=False)
        k = min(self.n_components, len(s))
        self.effective_components_ = k
        self.x_weights_ = Cxx_inv_sqrt @ U[:, :k]
        self.y_weights_ = Cyy_inv_sqrt @ Vt[:k, :].T
        self.corrs_ = np.clip(s[:k], 0.0, 1.0)
        return self

    def transform(self, X: np.ndarray, Y: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        X = np.asarray(X, dtype=np.float64)
        Y = np.asarray(Y, dtype=np.float64)
        if X.ndim != 2 or Y.ndim != 2 or X.shape[1] != len(self.x_mean_) or Y.shape[1] != len(self.y_mean_):
            raise ValueError("Transform inputs do not match fitted feature dimensions.")
        return (X - self.x_mean_) @ self.x_weights_, (Y - self.y_mean_) @ self.y_weights_

    def score_correlations(self, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
        U, V = self.transform(X, Y)
        out = []
        for i in range(U.shape[1]):
            if np.std(U[:, i]) < 1e-12 or np.std(V[:, i]) < 1e-12:
                out.append(0.0)
            else:
                out.append(float(np.corrcoef(U[:, i], V[:, i])[0, 1]))
        return np.array(out)
