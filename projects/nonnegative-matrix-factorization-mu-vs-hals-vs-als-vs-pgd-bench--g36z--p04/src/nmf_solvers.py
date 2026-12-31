import numpy as np

def make_nmf_problem(m: int, n: int, rank: int, noise: float, rng: np.random.Generator):
    W_true = rng.exponential(scale=1.0, size=(m, rank))
    H_true = rng.exponential(scale=1.0, size=(rank, n))
    X = W_true @ H_true + noise * rng.uniform(0.0, 1.0, size=(m, n))
    W0 = rng.uniform(0.1, 1.0, size=(m, rank))
    H0 = rng.uniform(0.1, 1.0, size=(rank, n))
    return X, W0, H0

def _validate_nmf(X: np.ndarray, W0: np.ndarray, H0: np.ndarray):
    if np.any(X < 0):
        raise ValueError("NMF input matrix X must be non-negative")
    if np.any(W0 < 0) or np.any(H0 < 0):
        raise ValueError("Initial factors W0, H0 must be non-negative")

def rel_err(X: np.ndarray, W: np.ndarray, H: np.ndarray) -> float:
    xnorm = float(np.linalg.norm(X, "fro"))
    if xnorm == 0.0:
        return float(np.linalg.norm(W @ H, "fro"))
    return float(np.linalg.norm(X - W @ H, "fro") / xnorm)

def _zero_shortcut(X, W0, H0, iters, track_history):
    if float(np.linalg.norm(X, "fro")) == 0.0:
        W = np.zeros_like(W0); H = np.zeros_like(H0)
        return W, H, ([0.0] * iters if track_history else [])
    return None

def nmf_mu(X: np.ndarray, W0: np.ndarray, H0: np.ndarray, iters: int = 80, track_history: bool = False):
    _validate_nmf(X, W0, H0)
    z = _zero_shortcut(X, W0, H0, iters, track_history)
    if z is not None: return z
    W = W0.copy(); H = H0.copy(); eps = 1e-12
    hist = []
    for _ in range(iters):
        H *= (W.T @ X) / (W.T @ W @ H + eps)
        W *= (X @ H.T) / (W @ (H @ H.T) + eps)
        if track_history:
            hist.append(rel_err(X, W, H))
    return W, H, hist

def nmf_hals(X: np.ndarray, W0: np.ndarray, H0: np.ndarray, iters: int = 80, track_history: bool = False):
    _validate_nmf(X, W0, H0)
    z = _zero_shortcut(X, W0, H0, iters, track_history)
    if z is not None: return z
    W = W0.copy(); H = H0.copy(); r = W.shape[1]; eps = 1e-12
    hist = []
    for _ in range(iters):
        WtX = W.T @ X; WtW = W.T @ W
        for j in range(r):
            H[j] = np.maximum(0.0, H[j] + (WtX[j] - WtW[j] @ H) / (WtW[j, j] + eps))
        XHt = X @ H.T; HHt = H @ H.T
        for j in range(r):
            W[:, j] = np.maximum(0.0, W[:, j] + (XHt[:, j] - W @ HHt[:, j]) / (HHt[j, j] + eps))
        if track_history:
            hist.append(rel_err(X, W, H))
    return W, H, hist

def nmf_projected_als(X: np.ndarray, W0: np.ndarray, H0: np.ndarray, iters: int = 80, track_history: bool = False):
    """Heuristic Projected ALS (clamping unconstrained LS to >=0; fast but not strictly monotone)."""
    _validate_nmf(X, W0, H0)
    z = _zero_shortcut(X, W0, H0, iters, track_history)
    if z is not None: return z
    W = W0.copy(); H = H0.copy(); r = W.shape[1]; reg = 1e-6 * np.eye(r)
    hist = []
    for _ in range(iters):
        H = np.maximum(0.0, np.linalg.solve(W.T @ W + reg, W.T @ X))
        W = np.maximum(0.0, np.linalg.solve(H @ H.T + reg, H @ X.T).T)
        if track_history:
            hist.append(rel_err(X, W, H))
    return W, H, hist

def nmf_pgd(X: np.ndarray, W0: np.ndarray, H0: np.ndarray, iters: int = 80, track_history: bool = False):
    _validate_nmf(X, W0, H0)
    z = _zero_shortcut(X, W0, H0, iters, track_history)
    if z is not None: return z
    W = W0.copy(); H = H0.copy(); eps = 1e-12
    hist = []
    for _ in range(iters):
        WtW = W.T @ W
        Lh = max(float(np.linalg.norm(WtW, 2)), eps)
        H = np.maximum(0.0, H - (WtW @ H - W.T @ X) / Lh)
        HHt = H @ H.T
        Lw = max(float(np.linalg.norm(HHt, 2)), eps)
        W = np.maximum(0.0, W - (W @ HHt - X @ H.T) / Lw)
        if track_history:
            hist.append(rel_err(X, W, H))
    return W, H, hist

SOLVERS = {
    "Multiplicative (MU)": nmf_mu,
    "HALS (Coord. Descent)": nmf_hals,
    "Projected ALS": nmf_projected_als,
    "Projected Grad. (PGD)": nmf_pgd,
}
