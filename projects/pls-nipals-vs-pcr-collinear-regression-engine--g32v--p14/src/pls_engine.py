"""Partial Least Squares (PLS1/PLS2 via NIPALS) vs Principal Component Regression (PCR) (V2)."""
from __future__ import annotations
import numpy as np


class NIPALSPLS:
    def __init__(self, n_components: int = 3, scale: bool = False, max_iter: int = 500, tol: float = 1e-10):
        if n_components < 1:
            raise ValueError("n_components must be >= 1")
        self.n_components = n_components
        self.scale = scale
        self.max_iter = max_iter
        self.tol = tol
        self._fitted = False

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "NIPALSPLS":
        X = np.asarray(X, dtype=np.float64)
        Y_in = np.asarray(Y, dtype=np.float64)
        self._y_1d_ = (Y_in.ndim == 1)
        Y = Y_in[:, None] if self._y_1d_ else Y_in
        n, p = X.shape
        m = Y.shape[1]
        k = min(self.n_components, n, p)
        self.x_mean_ = X.mean(axis=0)
        self.y_mean_ = Y.mean(axis=0)
        if self.scale:
            xs = X.std(axis=0)
            self.x_scale_ = np.where(xs > 1e-12, xs, 1.0)
        else:
            self.x_scale_ = np.ones(p, dtype=np.float64)
        Xk = (X - self.x_mean_) / self.x_scale_
        Yk = Y - self.y_mean_

        W = np.zeros((p, k))
        P = np.zeros((p, k))
        Q = np.zeros((m, k))
        T = np.zeros((n, k))
        actual_k = 0

        for a in range(k):
            col_norms = np.linalg.norm(Yk, axis=0)
            best_col = int(np.argmax(col_norms))
            if col_norms[best_col] < 1e-15:
                break
            u = Yk[:, best_col].copy()
            w = np.zeros(p)
            t = np.zeros(n)
            for _ in range(self.max_iter):
                w = Xk.T @ u
                wn = np.linalg.norm(w)
                if wn < 1e-15:
                    break
                w /= wn
                t = Xk @ w
                tn2 = float(t @ t)
                if tn2 < 1e-15:
                    break
                q = (Yk.T @ t) / tn2
                u_new = Yk @ q
                un = np.linalg.norm(u_new)
                if un > 1e-15:
                    u_new /= un
                if np.linalg.norm(u_new - u) < self.tol:
                    u = u_new
                    break
                u = u_new
            t_norm2 = float(t @ t)
            if t_norm2 < 1e-15:
                break
            p_vec = (Xk.T @ t) / t_norm2
            q_vec = (Yk.T @ t) / t_norm2
            W[:, a] = w
            P[:, a] = p_vec
            Q[:, a] = q_vec
            T[:, a] = t
            Xk = Xk - np.outer(t, p_vec)
            Yk = Yk - np.outer(t, q_vec)
            actual_k += 1

        self.W_ = W[:, :actual_k]
        self.P_ = P[:, :actual_k]
        self.Q_ = Q[:, :actual_k]
        self.T_ = T[:, :actual_k]
        if actual_k == 0:
            self.rotations_ = np.zeros((p, 0))
            self.coef_ = np.zeros((p, m))
        else:
            self.rotations_ = self.W_ @ np.linalg.pinv(self.P_.T @ self.W_)
            self.coef_ = self.rotations_ @ self.Q_.T
        self._fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("Model must be fitted before predict()")
        Xc = (np.asarray(X, dtype=np.float64) - self.x_mean_) / self.x_scale_
        pred = Xc @ self.coef_ + self.y_mean_
        return pred.ravel() if self._y_1d_ else pred

    def score(self, X: np.ndarray, Y: np.ndarray) -> float:
        pred = self.predict(X)
        y_true = np.asarray(Y, dtype=np.float64)
        ss_res = float(np.sum((y_true - pred) ** 2))
        ss_tot = float(np.sum((y_true - np.mean(y_true, axis=0)) ** 2))
        return 1.0 - ss_res / max(ss_tot, 1e-15)

    def vip_scores(self) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("Model must be fitted before vip_scores()")
        p = self.W_.shape[0]
        if self.W_.shape[1] == 0:
            return np.zeros(p)
        ssy = np.sum((self.T_ ** 2), axis=0) * np.sum((self.Q_ ** 2), axis=0)
        total_ssy = max(float(np.sum(ssy)), 1e-15)
        return np.sqrt(p * ((self.W_ ** 2) @ ssy) / total_ssy)


class PCRRegressor:
    def __init__(self, n_components: int = 3, scale: bool = False):
        if n_components < 1:
            raise ValueError("n_components must be >= 1")
        self.n_components = n_components
        self.scale = scale

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "PCRRegressor":
        X = np.asarray(X, dtype=np.float64)
        Y_in = np.asarray(Y, dtype=np.float64)
        self._y_1d_ = (Y_in.ndim == 1)
        Y = Y_in[:, None] if self._y_1d_ else Y_in
        self.x_mean_ = X.mean(axis=0)
        self.y_mean_ = Y.mean(axis=0)
        if self.scale:
            xs = X.std(axis=0)
            self.x_scale_ = np.where(xs > 1e-12, xs, 1.0)
        else:
            self.x_scale_ = np.ones(X.shape[1], dtype=np.float64)
        Xc = (X - self.x_mean_) / self.x_scale_
        Yc = Y - self.y_mean_
        _, _, Vt = np.linalg.svd(Xc, full_matrices=False)
        k = min(self.n_components, Vt.shape[0])
        V = Vt[:k].T
        Z = Xc @ V
        beta_z, _, _, _ = np.linalg.lstsq(Z, Yc, rcond=None)
        self.coef_ = V @ beta_z
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xc = (np.asarray(X, dtype=np.float64) - self.x_mean_) / self.x_scale_
        pred = Xc @ self.coef_ + self.y_mean_
        return pred.ravel() if self._y_1d_ else pred


def cross_val_rmse(model_cls, X: np.ndarray, Y: np.ndarray, n_components: int, folds: int = 5) -> float:
    n = len(X)
    idx = np.arange(n)
    fold_sizes = np.array_split(idx, folds)
    sq_errs = []
    for f in range(folds):
        val_idx = fold_sizes[f]
        tr_idx = np.concatenate([fold_sizes[j] for j in range(folds) if j != f])
        m = model_cls(n_components=n_components).fit(X[tr_idx], Y[tr_idx])
        pred = m.predict(X[val_idx])
        sq_errs.append(np.mean((pred - Y[val_idx]) ** 2))
    return float(np.sqrt(np.mean(sq_errs)))


def make_collinear_dataset(n: int = 120, p: int = 25, seed: int = 42):
    rng = np.random.default_rng(seed)
    z_noise = rng.standard_normal((n, 3)) * 5.0
    z_sig = rng.standard_normal((n, 2)) * 1.0
    L_noise = rng.standard_normal((3, p))
    L_sig = rng.standard_normal((2, p))
    X = z_noise @ L_noise + z_sig @ L_sig + rng.standard_normal((n, p)) * 0.2
    y = 3.0 * z_sig[:, 0] - 2.0 * z_sig[:, 1] + rng.standard_normal(n) * 0.25
    return X, y
