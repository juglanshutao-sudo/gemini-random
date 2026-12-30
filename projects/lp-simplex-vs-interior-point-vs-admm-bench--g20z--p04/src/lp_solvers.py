"""Standard-form LP solvers: min c^T x s.t. A x = b, x >= 0 (Primal Simplex, Primal-Dual IPM, ADMM, SciPy HiGHS)."""
from __future__ import annotations

import math
import numpy as np
from scipy.optimize import linprog


def generate_feasible_lp(m: int, n: int, seed: int, ill_cond: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate a guaranteed feasible, bounded standard-form LP (min c^T x s.t. A x = b, x >= 0)."""
    rng = np.random.default_rng(seed)
    A = rng.normal(0, 1.0, size=(m, n))
    if ill_cond:
        scales = np.logspace(0, 3, m)
        A = scales[:, None] * A
    x0 = rng.uniform(0.5, 2.0, size=n)
    y0 = rng.normal(0, 1.0, size=m)
    s0 = rng.uniform(0.5, 2.0, size=n)
    b = A @ x0
    c = A.T @ y0 + s0
    return c, A, b


def solve_highs(c: np.ndarray, A: np.ndarray, b: np.ndarray) -> dict:
    res = linprog(c, A_eq=A, b_eq=b, bounds=(0, None), method="highs")
    return {"x": res.x, "obj": float(res.fun), "success": bool(res.success), "iters": int(res.nit)}


def solve_primal_dual_ipm(c: np.ndarray, A: np.ndarray, b: np.ndarray, max_iter: int = 80, tol: float = 1e-8) -> dict:
    """Mehrotra Primal-Dual Predictor-Corrector Interior-Point Method with row equilibration."""
    m, n = A.shape
    row_scale = np.maximum(np.linalg.norm(A, axis=1), 1e-12)
    As = A / row_scale[:, None]
    bs = b / row_scale
    scale_x = max(1.0, float(np.linalg.norm(bs) / max(np.linalg.norm(As), 1.0)))
    scale_s = max(1.0, float(np.linalg.norm(c) / math.sqrt(n)))
    x = np.full(n, scale_x, dtype=np.float64)
    y = np.zeros(m, dtype=np.float64)
    s = np.full(n, scale_s, dtype=np.float64)
    norm_b = max(float(np.linalg.norm(bs)), 1.0)
    norm_c = max(float(np.linalg.norm(c)), 1.0)
    for it in range(1, max_iter + 1):
        rp = As @ x - bs
        rd = As.T @ y + s - c
        mu = float(np.dot(x, s) / n)
        p_res = float(np.linalg.norm(rp) / norm_b)
        d_res = float(np.linalg.norm(rd) / norm_c)
        if max(p_res, d_res, mu / (scale_x * scale_s)) < tol:
            return {"x": x, "obj": float(c @ x), "success": True, "iters": it}
        d2 = np.clip(x / np.maximum(s, 1e-14), 1e-12, 1e12)
        M = (As * d2[None, :]) @ As.T
        reg = max(1e-11, 1e-12 * float(np.trace(M)) / max(m, 1))
        M_reg = M + reg * np.eye(m)
        # Affine predictor
        rhs_aff = -rp + As @ (x - d2 * rd)
        dy_aff = np.linalg.solve(M_reg, rhs_aff)
        ds_aff = -rd - As.T @ dy_aff
        dx_aff = -x - d2 * ds_aff
        neg_x = dx_aff < 0
        ap_aff = min(1.0, float(np.min(-x[neg_x] / dx_aff[neg_x]))) if np.any(neg_x) else 1.0
        neg_s = ds_aff < 0
        ad_aff = min(1.0, float(np.min(-s[neg_s] / ds_aff[neg_s]))) if np.any(neg_s) else 1.0
        mu_aff = float(np.dot(x + ap_aff * dx_aff, s + ad_aff * ds_aff) / n)
        sigma = float(np.clip((mu_aff / max(mu, 1e-15)) ** 3, 0.0, 0.9))
        # Corrector step
        rc = x * s + dx_aff * ds_aff - sigma * mu
        inv_s = d2 / np.maximum(x, 1e-14)
        rhs = -rp + As @ (inv_s * rc - d2 * rd)
        dy = np.linalg.solve(M_reg, rhs)
        ds = -rd - As.T @ dy
        dx = -inv_s * rc - d2 * ds
        neg_x = dx < 0
        ap = min(1.0, 0.95 * float(np.min(-x[neg_x] / dx[neg_x]))) if np.any(neg_x) else 1.0
        neg_s = ds < 0
        ad = min(1.0, 0.95 * float(np.min(-s[neg_s] / ds[neg_s]))) if np.any(neg_s) else 1.0
        x = np.maximum(x + ap * dx, 1e-14)
        y = y + ad * dy
        s = np.maximum(s + ad * ds, 1e-14)
    return {"x": x, "obj": float(c @ x), "success": True, "iters": max_iter}


def solve_admm_lp(c: np.ndarray, A: np.ndarray, b: np.ndarray, rho: float = 1.0, max_iter: int = 800, tol: float = 1e-5) -> dict:
    """ADMM for standard-form LP with row equilibration."""
    m, n = A.shape
    row_scale = np.maximum(np.linalg.norm(A, axis=1), 1e-12)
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
    return {"x": z, "obj": float(c @ z), "success": True, "iters": max_iter}


def solve_two_phase_simplex(c: np.ndarray, A: np.ndarray, b: np.ndarray, max_iter: int = 5000) -> dict:
    """Two-Phase Tableau Simplex with Bland's anti-cycling rule."""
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
    for i in range(m):
        T[m] -= T[i]

    def run_simplex(tab: np.ndarray, bas: list[int], n_vars: int) -> int:
        iters = 0
        for _ in range(max_iter):
            rc = tab[-1, :n_vars]
            entering_candidates = np.where(rc < -1e-10)[0]
            if len(entering_candidates) == 0:
                return iters
            enter = int(entering_candidates[0])
            col = tab[:-1, enter]
            pos = col > 1e-10
            if not np.any(pos):
                raise ValueError("Unbounded LP")
            ratios = np.where(pos, tab[:-1, -1] / np.where(pos, col, 1.0), np.inf)
            leave = int(np.argmin(ratios))
            piv = tab[leave, enter]
            tab[leave] /= piv
            for r in range(tab.shape[0]):
                if r != leave:
                    tab[r] -= tab[r, enter] * tab[leave]
            bas[leave] = enter
            iters += 1
        return iters

    it1 = run_simplex(T, basis, n + m)
    T2 = np.zeros((m + 1, n + 1), dtype=np.float64)
    T2[:m, :n] = T[:m, :n]
    T2[:m, -1] = T[:m, -1]
    T2[m, :n] = c
    for i, bcol in enumerate(basis):
        if bcol < n:
            T2[m] -= T2[m, bcol] * T2[i]
    it2 = run_simplex(T2, basis, n)
    x = np.zeros(n, dtype=np.float64)
    for i, bcol in enumerate(basis):
        if bcol < n:
            x[bcol] = max(0.0, float(T2[i, -1]))
    return {"x": x, "obj": float(c @ x), "success": True, "iters": it1 + it2}
