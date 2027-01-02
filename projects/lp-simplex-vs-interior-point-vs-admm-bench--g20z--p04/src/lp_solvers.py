"""Standard-form LP solvers: min c^T x s.t. A x = b, x >= 0 (Two-Phase Simplex, Primal-Dual IPM, ADMM, SciPy HiGHS)."""
from __future__ import annotations

import numpy as np
from scipy.optimize import linprog


def generate_feasible_lp(m: int, n: int, seed: int, ill_cond: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate a guaranteed feasible, bounded standard-form LP; ill_cond uses true SVD spectral condition number kappa=10^4."""
    rng = np.random.default_rng(seed)
    A = rng.normal(0, 1.0, size=(m, n))
    if ill_cond:
        U, _, Vt = np.linalg.svd(A, full_matrices=False)
        sigmas = np.geomspace(1.0, 1e-4, m)
        A = (U * sigmas[None, :]) @ Vt
    x0 = rng.uniform(0.5, 2.0, size=n)
    y0 = rng.normal(0, 1.0, size=m)
    s0 = rng.uniform(0.5, 2.0, size=n)
    b = A @ x0
    c = A.T @ y0 + s0
    return c, A, b


def solve_highs(c: np.ndarray, A: np.ndarray, b: np.ndarray) -> dict:
    res = linprog(c, A_eq=A, b_eq=b, bounds=(0, None), method="highs")
    return {"x": res.x, "obj": float(res.fun) if res.success else float("nan"), "success": bool(res.success), "iters": int(res.nit)}


def solve_primal_dual_ipm(c: np.ndarray, A: np.ndarray, b: np.ndarray, max_iter: int = 80, tol: float = 1e-8) -> dict:
    """Mehrotra Primal-Dual Predictor-Corrector Interior-Point Method with row equilibration."""
    m, n = A.shape
    row_norms = np.linalg.norm(A, axis=1)
    row_scale = np.where(row_norms > 1e-12, row_norms, 1.0)
    As = A / row_scale[:, None]
    bs = b / row_scale

    x = np.ones(n, dtype=np.float64)
    y = np.zeros(m, dtype=np.float64)
    s = np.ones(n, dtype=np.float64)
    b_norm = 1.0 + float(np.linalg.norm(bs))
    c_norm = 1.0 + float(np.linalg.norm(c))

    for it in range(1, max_iter + 1):
        rp = As @ x - bs
        rd = As.T @ y + s - c
        mu = float(np.dot(x, s) / n)
        p_res = float(np.linalg.norm(rp) / b_norm)
        d_res = float(np.linalg.norm(rd) / c_norm)
        if max(p_res, d_res, mu) < tol:
            return {"x": x, "obj": float(c @ x), "success": True, "iters": it}
        d2 = x / np.maximum(s, 1e-15)
        M = (As * d2[None, :]) @ As.T + 1e-12 * np.eye(m)
        rhs_aff = -rp + As @ (x - d2 * rd)
        try:
            dy_aff = np.linalg.solve(M, rhs_aff)
        except np.linalg.LinAlgError:
            return {"x": x, "obj": float(c @ x), "success": False, "iters": it}
        ds_aff = -rd - As.T @ dy_aff
        dx_aff = -x - d2 * ds_aff
        neg_x = dx_aff < 0
        alpha_p_aff = min(1.0, float(np.min(-x[neg_x] / dx_aff[neg_x]))) if np.any(neg_x) else 1.0
        neg_s = ds_aff < 0
        alpha_d_aff = min(1.0, float(np.min(-s[neg_s] / ds_aff[neg_s]))) if np.any(neg_s) else 1.0
        mu_aff = float(np.dot(x + alpha_p_aff * dx_aff, s + alpha_d_aff * ds_aff) / n)
        sigma = float(np.clip((mu_aff / max(mu, 1e-15)) ** 3, 0.0, 1.0))
        rc = x * s + dx_aff * ds_aff - sigma * mu
        rhs = -rp + As @ (rc / np.maximum(s, 1e-15) - d2 * rd)
        try:
            dy = np.linalg.solve(M, rhs)
        except np.linalg.LinAlgError:
            return {"x": x, "obj": float(c @ x), "success": False, "iters": it}
        ds = -rd - As.T @ dy
        dx = -(rc + x * ds) / np.maximum(s, 1e-15)
        neg_x = dx < 0
        alpha_p = min(1.0, 0.99 * float(np.min(-x[neg_x] / dx[neg_x]))) if np.any(neg_x) else 1.0
        neg_s = ds < 0
        alpha_d = min(1.0, 0.99 * float(np.min(-s[neg_s] / ds[neg_s]))) if np.any(neg_s) else 1.0
        x = np.maximum(x + alpha_p * dx, 1e-14)
        y = y + alpha_d * dy
        s = np.maximum(s + alpha_d * ds, 1e-14)
    return {"x": x, "obj": float(c @ x), "success": False, "iters": max_iter}


def solve_admm_lp(c: np.ndarray, A: np.ndarray, b: np.ndarray, rho: float = 1.0, max_iter: int = 800, tol: float = 1e-5) -> dict:
    """ADMM for standard-form LP with row equilibration and honest convergence status."""
    m, n = A.shape
    row_norms = np.linalg.norm(A, axis=1)
    row_scale = np.where(row_norms > 1e-12, row_norms, 1.0)
    As = A / row_scale[:, None]
    bs = b / row_scale

    AAt = As @ As.T + 1e-12 * np.eye(m)
    L = np.linalg.cholesky(AAt)
    z = np.ones(n, dtype=np.float64)
    u = np.zeros(n, dtype=np.float64)
    for it in range(1, max_iter + 1):
        v = z - u - c / rho
        r = As @ v - bs
        tmp = np.linalg.solve(L, r)
        lam = np.linalg.solve(L.T, tmp)
        x = v - As.T @ lam
        z_new = np.maximum(x + u, 0.0)
        u = u + x - z_new
        r_primal = float(np.linalg.norm(x - z_new))
        r_dual = float(rho * np.linalg.norm(z_new - z))
        z = z_new
        if r_primal < tol and r_dual < tol:
            return {"x": z, "obj": float(c @ z), "success": True, "iters": it}
    return {"x": z, "obj": float(c @ z), "success": False, "iters": max_iter}


def solve_two_phase_simplex(c: np.ndarray, A: np.ndarray, b: np.ndarray, max_iter: int = 5000) -> dict:
    """Two-Phase Tableau Simplex with true Bland's anti-cycling rule, infeasibility check, and vectorized pivots."""
    m, n = A.shape
    A2 = A.copy()
    b2 = b.copy()
    neg = b2 < 0
    A2[neg] = -A2[neg]
    b2[neg] = -b2[neg]

    T = np.zeros((m + 1, n + m + 1), dtype=np.float64)
    T[:m, :n] = A2
    T[:m, n:n + m] = np.eye(m)
    T[:m, -1] = b2
    T[m, n:n + m] = 1.0
    basis = list(range(n, n + m))
    T[m] -= np.sum(T[:m], axis=0)

    def pivot(tab: np.ndarray, leave: int, enter: int):
        tab[leave] /= tab[leave, enter]
        factors = tab[:, enter].copy()
        factors[leave] = 0.0
        tab -= factors[:, None] * tab[leave:leave + 1, :]

    def run_simplex(tab: np.ndarray, bas: list[int], n_vars: int) -> tuple[int, bool]:
        iters = 0
        for _ in range(max_iter):
            rc = tab[-1, :n_vars]
            entering_candidates = np.where(rc < -1e-10)[0]
            if len(entering_candidates) == 0:
                return iters, True
            enter = int(entering_candidates[0])  # Bland's rule: smallest variable index
            col = tab[:-1, enter]
            pos = col > 1e-10
            if not np.any(pos):
                return iters, False  # Unbounded
            ratios = np.where(pos, tab[:-1, -1] / np.where(pos, col, 1.0), np.inf)
            min_ratio = float(np.min(ratios))
            tied = np.where(pos & (np.abs(ratios - min_ratio) <= 1e-12 * max(1.0, min_ratio)))[0]
            # True Bland's rule: among tied rows, leave the one with smallest basic variable index bas[r]
            leave = int(min(tied, key=lambda r: bas[int(r)]))
            pivot(tab, leave, enter)
            bas[leave] = enter
            iters += 1
        return iters, False

    it1, ok1 = run_simplex(T, basis, n + m)
    if not ok1 or abs(float(T[m, -1])) > 1e-7:
        return {"x": np.zeros(n), "obj": float("nan"), "success": False, "iters": it1}

    # Pivot out any degenerate artificial variables still in the basis
    for r in range(m):
        if basis[r] >= n:
            nz = np.where(np.abs(T[r, :n]) > 1e-10)[0]
            if len(nz) > 0:
                enter = int(nz[0])
                pivot(T, r, enter)
                basis[r] = enter

    # Phase II: drop artificial columns
    T2 = np.zeros((m + 1, n + 1), dtype=np.float64)
    T2[:m, :n] = T[:m, :n]
    T2[:m, -1] = T[:m, -1]
    T2[m, :n] = c
    for i, bcol in enumerate(basis):
        if bcol < n:
            T2[m] -= T2[m, bcol] * T2[i]
    it2, ok2 = run_simplex(T2, basis, n)
    x = np.zeros(n, dtype=np.float64)
    for i, bcol in enumerate(basis):
        if bcol < n:
            x[bcol] = max(0.0, float(T2[i, -1]))
    return {"x": x, "obj": float(c @ x), "success": ok2, "iters": it1 + it2}
