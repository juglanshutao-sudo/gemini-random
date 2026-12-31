"""Partial Least Squares (PLS1/PLS2 via NIPALS) vs Principal Component Regression (PCR)."""
from __future__ import annotations
import numpy as np


class NIPALSPLS:
    def __init__(self, n_components: int = 3, max_iter: int = 500, tol: float = 1e-10):
        self.n_components = n_components
        self.max_iter = max_iter
        self.tol = tol

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "NIPALSPLS":
        X = np.asarray(X, dtype=np.float64)
        Y = np.asarray(Y, dtype=np.float64)
        if Y.ndim == 1:
            Y = Y[:, None]
        n, p = X.shape
        m = Y.shape[1]
        k = min(self.n_components, n, p)
        self.x_mean_ = X.mean(axis=0)
        self.y_mean_ = Y.mean(axis=0)
        Xk = X - self.x_mean_
        Yk = Y - self.y_mean_

        W = np.zeros((p, k))
        P = np.zeros((p, k))
        Q = np.zeros((m, k))
        T = np.zeros((n, k))

        for a in range(k):
            u = Yk[:, 0].copy()
            if np.linalg.norm(u) < 1e-15:
                break
            for _ in range(self.max_iter):
                w = Xk.T @ u
                wn = np.linalg.norm(w)
                if wn < 1e-15:
                    break
                w /= wn
                t = Xk @ w
                q = (Yk.T @ t) / max(float(t @ t), 1e-15)
                u_new = Yk @ q
                un = np.linalg.norm(u_new)
                if un > 1e-15:
                    u_new /= un
                if np.linalg.norm(u_new - u) < self.tol:
                    u = u_new
                    break
                u = u_new
            t_norm2 = max(float(t @ t), 1e-15)
            p_vec = (Xk.T @ t) / t_norm2
            q_vec = (Yk.T @ t) / t_norm2
            W[:, a] = w
            P[:, a] = p_vec
            Q[:, a] = q_vec
            T[:, a] = t
            Xk = Xk - np.outer(t, p_vec)
            Yk = Yk - np.outer(t, q_vec)

        self.W_, self.P_, self.Q_, self.T_ = W, P, Q, T
        self.rotations_ = W @ np.linalg.pinv(P.T @ W)
        self.coef_ = self.rotations_ @ Q.T
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xc = np.asarray(X, dtype=np.float64) - self.x_mean_
        return Xc @ self.coef_ + self.y_mean_

    def vip_scores(self) -> np.ndarray:
        """Variable Importance in Projection (VIP) scores."""
        p, k = self.W_.shape
        ssy = np.sum((self.T_ ** 2), axis=0) * np.sum((self.Q_ ** 2), axis=0)
        total_ssy = max(float(np.sum(ssy)), 1e-15)
        weights = self.W_ ** 2
        return np.sqrt(p * (weights @ ssy) / total_ssy)


class PCRRegressor:
    def __init__(self, n_components: int = 3):
        self.n_components = n_components

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "PCRRegressor":
        X = np.asarray(X, dtype=np.float64)
        Y = np.asarray(Y, dtype=np.float64)
        if Y.ndim == 1:
            Y = Y[:, None]
        self.x_mean_ = X.mean(axis=0)
        self.y_mean_ = Y.mean(axis=0)
        Xc = X - self.x_mean_
        Yc = Y - self.y_mean_
        _, _, Vt = np.linalg.svd(Xc, full_matrices=False)
        k = min(self.n_components, Vt.shape[0])
        V = Vt[:k].T
        Z = Xc @ V
        beta_z, _, _, _ = np.linalg.lstsq(Z, Yc, rcond=None)
        self.coef_ = V @ beta_z
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xc = np.asarray(X, dtype=np.float64) - self.x_mean_
        return Xc @ self.coef_ + self.y_mean_


def make_collinear_dataset(n: int = 120, p: int = 25, seed: int = 42):
    rng = np.random.default_rng(seed)
    # 3 high-variance noise latent factors + 2 smaller signal latent factors
    z_noise = rng.standard_normal((n, 3)) * 5.0
    z_sig = rng.standard_normal((n, 2)) * 1.0
    L_noise = rng.standard_normal((3, p))
    L_sig = rng.standard_normal((2, p))
    X = z_noise @ L_noise + z_sig @ L_sig + rng.standard_normal((n, p)) * 0.2
    y = 3.0 * z_sig[:, 0] - 2.0 * z_sig[:, 1] + rng.standard_normal(n) * 0.25
    return X, y
