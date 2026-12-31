import numpy as np


def make_simplex_qp(n: int, cond: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Generate strongly convex QP: min_{x in Delta_n} 0.5 * x^T Q x - c^T x."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 3:
        raise ValueError("n must be >= 3")
    rng = np.random.default_rng(seed)
    U, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs = np.geomspace(1.0, cond, n)
    Q = U @ np.diag(eigs) @ U.T
    Q = 0.5 * (Q + Q.T)
    # Place unconstrained minimizer slightly outside simplex so solution lies on a sparse face
    x_target = np.zeros(n)
    k_active = max(2, n // 5)
    idx = rng.choice(n, size=k_active, replace=False)
    w = rng.uniform(0.5, 2.0, size=k_active)
    x_target[idx] = w / np.sum(w)
    c = Q @ x_target + rng.normal(0.0, 0.35, size=n)
    return Q, c


def _obj(Q: np.ndarray, c: np.ndarray, x: np.ndarray) -> float:
    return float(0.5 * (x @ (Q @ x)) - c @ x)


def project_simplex(v: np.ndarray) -> np.ndarray:
    """Euclidean projection onto the probability simplex (Duchi et al. 2008)."""
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u) - 1.0
    ind = np.arange(1, len(v) + 1)
    cond = u - cssv / ind > 0
    rho = int(ind[cond][-1])
    theta = cssv[cond][-1] / float(rho)
    return np.maximum(v - theta, 0.0)


def frank_wolfe(Q: np.ndarray, c: np.ndarray, max_iter: int = 400, tol: float = 1e-8):
    n = len(c)
    x = np.zeros(n)
    x[0] = 1.0
    for it in range(1, max_iter + 1):
        g = Q @ x - c
        s_idx = int(np.argmin(g))
        d = -x.copy()
        d[s_idx] += 1.0
        gap = float(-(g @ d))
        if gap <= tol:
            return x, _obj(Q, c, x), it, gap
        Qd = Q @ d
        denom = float(d @ Qd)
        gamma = min(1.0, max(0.0, gap / denom)) if denom > 1e-15 else 1.0
        x = x + gamma * d
    g = Q @ x - c
    s_idx = int(np.argmin(g))
    gap = float(g @ x - g[s_idx])
    return x, _obj(Q, c, x), max_iter, max(0.0, gap)


def away_step_frank_wolfe(Q: np.ndarray, c: np.ndarray, max_iter: int = 400, tol: float = 1e-8):
    n = len(c)
    x = np.zeros(n)
    x[0] = 1.0
    for it in range(1, max_iter + 1):
        g = Q @ x - c
        s_idx = int(np.argmin(g))
        active = np.where(x > 1e-12)[0]
        v_idx = int(active[int(np.argmax(g[active]))])
        d_fw = -x.copy()
        d_fw[s_idx] += 1.0
        gap_fw = float(-(g @ d_fw))
        if gap_fw <= tol:
            return x, _obj(Q, c, x), it, gap_fw
        d_aw = x.copy()
        d_aw[v_idx] -= 1.0
        gap_aw = float(-(g @ d_aw))
        if gap_fw >= gap_aw or x[v_idx] >= 1.0 - 1e-12:
            d, gamma_max, gap = d_fw, 1.0, gap_fw
        else:
            d, gamma_max, gap = d_aw, float(x[v_idx] / (1.0 - x[v_idx])), gap_aw
        Qd = Q @ d
        denom = float(d @ Qd)
        gamma = min(gamma_max, max(0.0, gap / denom)) if denom > 1e-15 else gamma_max
        x = np.maximum(0.0, x + gamma * d)
        x /= np.sum(x)
    g = Q @ x - c
    gap = float(g @ x - np.min(g))
    return x, _obj(Q, c, x), max_iter, max(0.0, gap)


def pairwise_frank_wolfe(Q: np.ndarray, c: np.ndarray, max_iter: int = 400, tol: float = 1e-8):
    n = len(c)
    x = np.zeros(n)
    x[0] = 1.0
    for it in range(1, max_iter + 1):
        g = Q @ x - c
        s_idx = int(np.argmin(g))
        active = np.where(x > 1e-12)[0]
        v_idx = int(active[int(np.argmax(g[active]))])
        gap_fw = float(g @ x - g[s_idx])
        if gap_fw <= tol:
            return x, _obj(Q, c, x), it, gap_fw
        d = np.zeros(n)
        d[s_idx] = 1.0
        d[v_idx] -= 1.0
        gamma_max = float(x[v_idx])
        gap_pw = float(g[v_idx] - g[s_idx])
        Qd = Q @ d
        denom = float(d @ Qd)
        gamma = min(gamma_max, max(0.0, gap_pw / denom)) if denom > 1e-15 else gamma_max
        x[s_idx] += gamma
        x[v_idx] = max(0.0, x[v_idx] - gamma)
    g = Q @ x - c
    gap = float(g @ x - np.min(g))
    return x, _obj(Q, c, x), max_iter, max(0.0, gap)


def projected_gradient_descent(Q: np.ndarray, c: np.ndarray, max_iter: int = 400, tol: float = 1e-8):
    n = len(c)
    L = float(np.linalg.norm(Q, 2))
    step = 1.0 / max(L, 1e-12)
    x = np.full(n, 1.0 / n)
    for it in range(1, max_iter + 1):
        g = Q @ x - c
        gap = float(g @ x - np.min(g))
        if gap <= tol:
            return x, _obj(Q, c, x), it, gap
        x = project_simplex(x - step * g)
    g = Q @ x - c
    gap = float(g @ x - np.min(g))
    return x, _obj(Q, c, x), max_iter, max(0.0, gap)
