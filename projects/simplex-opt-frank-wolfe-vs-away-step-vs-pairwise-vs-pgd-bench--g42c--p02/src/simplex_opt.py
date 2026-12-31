import numpy as np


def make_simplex_qp(n: int, cond: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    if not isinstance(n, int) or n < 1:
        raise ValueError("n must be >= 1")
    if cond < 1.0:
        raise ValueError("cond must be >= 1.0")
    rng = np.random.default_rng(seed)
    A = rng.standard_normal((n, n))
    U, _ = np.linalg.qr(A)
    eigs = np.geomspace(1.0, cond, n)
    Q = (U * eigs) @ U.T
    Q = 0.5 * (Q + Q.T)
    c = rng.standard_normal(n)
    return Q, c


def objective(Q: np.ndarray, c: np.ndarray, x: np.ndarray) -> float:
    return 0.5 * float(x @ (Q @ x)) + float(c @ x)


def project_simplex(v: np.ndarray) -> np.ndarray:
    """Euclidean projection onto the probability simplex (Duchi et al., 2008)."""
    v = np.asarray(v, dtype=np.float64)
    if v.ndim != 1 or v.size == 0:
        raise ValueError("v must be a non-empty 1D array")
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u) - 1.0
    ind = np.arange(1, len(v) + 1)
    cond = u - cssv / ind > 0
    rho = ind[cond][-1]
    theta = cssv[cond][-1] / float(rho)
    return np.maximum(v - theta, 0.0)


def _init_vertex(n: int) -> np.ndarray:
    x = np.zeros(n, dtype=np.float64)
    x[0] = 1.0
    return x


def frank_wolfe(Q: np.ndarray, c: np.ndarray, max_iter: int = 1500, tol: float = 1e-7):
    n = len(c)
    x = _init_vertex(n)
    g = Q @ x + c
    gap = 0.0
    for it in range(1, max_iter + 1):
        s_idx = int(np.argmin(g))
        gap = max(0.0, float(g @ x - g[s_idx]))
        if gap <= tol:
            return x, objective(Q, c, x), it, gap
        d = -x.copy()
        d[s_idx] += 1.0
        Qd = Q @ d
        denom = float(d @ Qd)
        gamma = 1.0 if denom <= 1e-18 else float(np.clip(-float(g @ d) / denom, 0.0, 1.0))
        x = x + gamma * d
        g = g + gamma * Qd
    return x, objective(Q, c, x), max_iter, gap


def away_step_frank_wolfe(Q: np.ndarray, c: np.ndarray, max_iter: int = 1500, tol: float = 1e-7):
    n = len(c)
    x = _init_vertex(n)
    g = Q @ x + c
    gap = 0.0
    for it in range(1, max_iter + 1):
        s_idx = int(np.argmin(g))
        active = np.where(x > 1e-12)[0]
        if active.size == 0:
            active = np.array([int(np.argmax(x))])
        v_idx = int(active[np.argmax(g[active])])
        gap_fw = max(0.0, float(g @ x - g[s_idx]))
        gap = gap_fw
        if gap_fw <= tol:
            return x, objective(Q, c, x), it, gap
        gap_away = float(g[v_idx] - g @ x)
        if gap_fw >= gap_away or x[v_idx] >= 1.0 - 1e-12:
            d = -x.copy()
            d[s_idx] += 1.0
            gamma_max = 1.0
        else:
            d = x.copy()
            d[v_idx] -= 1.0
            gamma_max = float(x[v_idx] / max(1.0 - x[v_idx], 1e-15))
        Qd = Q @ d
        denom = float(d @ Qd)
        gamma = gamma_max if denom <= 1e-18 else float(np.clip(-float(g @ d) / denom, 0.0, gamma_max))
        x = np.maximum(x + gamma * d, 0.0)
        x /= np.sum(x)
        g = Q @ x + c
    return x, objective(Q, c, x), max_iter, gap


def pairwise_frank_wolfe(Q: np.ndarray, c: np.ndarray, max_iter: int = 1500, tol: float = 1e-7):
    n = len(c)
    x = _init_vertex(n)
    g = Q @ x + c
    gap = 0.0
    for it in range(1, max_iter + 1):
        s_idx = int(np.argmin(g))
        active = np.where(x > 1e-12)[0]
        if active.size == 0:
            active = np.array([int(np.argmax(x))])
        v_idx = int(active[np.argmax(g[active])])
        gap = max(0.0, float(g @ x - g[s_idx]))
        if gap <= tol:
            return x, objective(Q, c, x), it, gap
        if s_idx == v_idx:
            return x, objective(Q, c, x), it, gap
        # Pairwise direction d = e_s - e_v: Qd = Q[:, s] - Q[:, v] in O(n)!
        Qd = Q[:, s_idx] - Q[:, v_idx]
        denom = float(Qd[s_idx] - Qd[v_idx])
        gamma_max = float(x[v_idx])
        gamma = gamma_max if denom <= 1e-18 else float(np.clip((g[v_idx] - g[s_idx]) / denom, 0.0, gamma_max))
        x[s_idx] += gamma
        x[v_idx] = max(0.0, x[v_idx] - gamma)
        s = float(np.sum(x))
        if abs(s - 1.0) > 1e-12:
            x /= s
        g = g + gamma * Qd
    return x, objective(Q, c, x), max_iter, gap


def projected_gradient_descent(Q: np.ndarray, c: np.ndarray, max_iter: int = 1500, tol: float = 1e-7, L: float | None = None):
    n = len(c)
    if L is None:
        L = float(np.linalg.norm(Q, 2))
    lr = 1.0 / max(L, 1e-12)
    x = _init_vertex(n)
    gap = 0.0
    for it in range(1, max_iter + 1):
        g = Q @ x + c
        s_idx = int(np.argmin(g))
        gap = max(0.0, float(g @ x - g[s_idx]))
        if gap <= tol:
            return x, objective(Q, c, x), it, gap
        x = project_simplex(x - lr * g)
    return x, objective(Q, c, x), max_iter, gap
