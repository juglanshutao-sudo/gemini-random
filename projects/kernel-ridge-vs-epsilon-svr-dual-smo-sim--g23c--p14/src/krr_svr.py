"""Kernel Ridge Regression vs Epsilon-SVR via True 2-Variable Dual SMO (preserving sum(beta)=0 & box bounds)."""
import numpy as np

def rbf_kernel(X1: np.ndarray, X2: np.ndarray, gamma: float = 0.5) -> np.ndarray:
    if gamma <= 0:
        raise ValueError("gamma must be > 0")
    d2 = np.sum(X1 ** 2, axis=1, keepdims=True) + np.sum(X2 ** 2, axis=1) - 2.0 * (X1 @ X2.T)
    return np.exp(-gamma * np.maximum(d2, 0.0))

class KernelRidgeRegressor:
    def __init__(self, alpha: float = 0.1, gamma: float = 0.5):
        if alpha < 0 or gamma <= 0:
            raise ValueError("alpha >= 0 and gamma > 0 required")
        self.alpha = alpha; self.gamma = gamma
    def fit(self, X: np.ndarray, y: np.ndarray):
        X = np.asarray(X, dtype=float); y = np.asarray(y, dtype=float)
        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("Invalid X/y shapes")
        self.X_ = X
        K = rbf_kernel(X, X, self.gamma)
        A = K + self.alpha * np.eye(len(X))
        try:
            self.dual_coef_ = np.linalg.solve(A, y)
        except np.linalg.LinAlgError:
            self.dual_coef_, *_ = np.linalg.lstsq(A, y, rcond=None)
        return self
    def predict(self, X: np.ndarray) -> np.ndarray:
        return rbf_kernel(np.asarray(X, dtype=float), self.X_, self.gamma) @ self.dual_coef_

class EpsilonSVR:
    """Epsilon-SVR solved via 2-variable dual SMO maintaining sum_i beta_i == 0 and -C <= beta_i <= C."""
    def __init__(self, C: float = 5.0, eps: float = 0.1, gamma: float = 0.5, max_iter: int = 800, tol: float = 1e-4):
        if C <= 0 or eps < 0 or gamma <= 0:
            raise ValueError("C > 0, eps >= 0, gamma > 0 required")
        self.C = C; self.eps = eps; self.gamma = gamma; self.max_iter = max_iter; self.tol = tol

    def fit(self, X: np.ndarray, y: np.ndarray):
        X = np.asarray(X, dtype=float); y = np.asarray(y, dtype=float)
        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("Invalid X/y shapes")
        n = len(X)
        self.X_ = X
        K = rbf_kernel(X, X, self.gamma)
        beta = np.zeros(n, dtype=float)
        f = np.zeros(n, dtype=float)  # K @ beta
        C, eps = self.C, self.eps
        self.converged_ = False
        self.n_iter_ = 0

        for it in range(1, self.max_iter + 1):
            self.n_iter_ = it
            # Subgradient bounds for b: for beta_i < C, f_i + b <= y_i + eps (upper); wait:
            # Primal residual r_i = y_i - f_i - b.
            # Optimal b satisfies: r_i >= eps if beta_i == C; r_i <= -eps if beta_i == -C; |r_i| <= eps if |beta_i| < C.
            # Define g_up_i (when we can increase beta_i): y_i - f_i - eps (if beta_i >= 0) or y_i - f_i + eps (if beta_i < 0)
            # Define g_dn_i (when we can decrease beta_i): y_i - f_i + eps (if beta_i <= 0) or y_i - f_i - eps (if beta_i > 0)
            g_up = np.full(n, -np.inf)
            g_dn = np.full(n, np.inf)
            for i in range(n):
                if beta[i] < C - 1e-12:
                    g_up[i] = y[i] - f[i] - (eps if beta[i] >= 0 else -eps)
                if beta[i] > -C + 1e-12:
                    g_dn[i] = y[i] - f[i] + (eps if beta[i] <= 0 else -eps)
            i_up = int(np.argmax(g_up))
            i_dn = int(np.argmin(g_dn))
            kkt_gap = float(g_up[i_up] - g_dn[i_dn])
            self.kkt_violation_ = max(0.0, kkt_gap)
            if kkt_gap <= self.tol:
                self.converged_ = True
                break
            eta = K[i_up, i_up] + K[i_dn, i_dn] - 2.0 * K[i_up, i_dn]
            if eta <= 1e-12:
                break
            # Piecewise quadratic 1D step delta > 0 increasing beta[i_up] and decreasing beta[i_dn]
            # Evaluate candidate breakpoints at 0-crossings and box limits
            d_max = min(C - beta[i_up], beta[i_dn] + C)
            delta = min(d_max, kkt_gap / eta)
            # Keep sign transitions clean (split at zero if crossing 0)
            if beta[i_up] < 0 and beta[i_up] + delta > 0:
                delta = -beta[i_up]
            if beta[i_dn] > 0 and beta[i_dn] - delta < 0:
                delta = min(delta, beta[i_dn])
            if delta <= 1e-12:
                break
            beta[i_up] += delta
            beta[i_dn] -= delta
            f += delta * (K[:, i_up] - K[:, i_dn])

        # Compute bias b from KKT free support vectors (or midpoint of feasible interval)
        free_pos = np.where((beta > 1e-6) & (beta < C - 1e-6))[0]
        free_neg = np.where((beta < -1e-6) & (beta > -C + 1e-6))[0]
        b_vals = []
        for idx in free_pos:
            b_vals.append(y[idx] - f[idx] - eps)
        for idx in free_neg:
            b_vals.append(y[idx] - f[idx] + eps)
        if b_vals:
            b = float(np.mean(b_vals))
        else:
            b_lo = max([y[i] - f[i] - eps for i in range(n) if beta[i] < C - 1e-6] or [0.0])
            b_hi = min([y[i] - f[i] + eps for i in range(n) if beta[i] > -C + 1e-6] or [0.0])
            b = 0.5 * (b_lo + b_hi)
        self.dual_coef_ = beta
        self.intercept_ = b
        self.support_ratio_ = float(np.mean(np.abs(beta) > 1e-4))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return rbf_kernel(np.asarray(X, dtype=float), self.X_, self.gamma) @ self.dual_coef_ + self.intercept_
