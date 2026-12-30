"""Strictly Convex Box-Constrained QP: min 0.5 x^T Q x + c^T x s.t. l <= x <= u (IPM, OSQP-ADMM, FISTA, SciPy SLSQP)."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


def generate_box_qp(n: int, seed: int, kappa: float = 10.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate strictly convex box-constrained QP with exact spectral condition number kappa."""
    rng = np.random.default_rng(seed)
    G = rng.normal(0, 1.0, size=(n, n))
    U, _ = np.linalg.qr(G)
    eigs = np.geomspace(1.0, kappa, n)
    Q = (U * eigs[None, :]) @ U.T
    Q = 0.5 * (Q + Q.T)
    x_unc = rng.normal(0.0, 1.2, size=n)
    c = -(Q @ x_unc)
    lb = np.full(n, -1.0, dtype=np.float64)
    ub = np.full(n, 1.0, dtype=np.float64)
    return Q, c, lb, ub


def qp_obj(Q: np.ndarray, c: np.ndarray, x: np.ndarray) -> float:
    return float(0.5 * (x @ (Q @ x)) + c @ x)


def solve_scipy_slsqp(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray) -> dict:
    bounds = list(zip(lb.tolist(), ub.tolist()))
    x0 = np.zeros_like(c)
    res = minimize(lambda x: 0.5 * (x @ (Q @ x)) + c @ x, x0, jac=lambda x: Q @ x + c,
                   method="L-BFGS-B", bounds=bounds, options={"ftol": 1e-14, "gtol": 1e-12})
    return {"x": res.x, "obj": qp_obj(Q, c, res.x), "success": bool(res.success), "iters": int(res.nit)}


def solve_qp_fista(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, max_iter: int = 800, tol: float = 1e-7) -> dict:
    """Nesterov Accelerated Projected Gradient (FISTA) with exact Lipschitz step 1/lambda_max(Q)."""
    L = float(np.linalg.eigvalsh(Q)[-1])
    step = 1.0 / L
    x = np.clip(np.zeros_like(c), lb, ub)
    y = x.copy()
    t = 1.0
    for it in range(1, max_iter + 1):
        grad = Q @ y + c
        x_new = np.clip(y - step * grad, lb, ub)
        if float(np.linalg.norm(x_new - x)) < tol * (1.0 + float(np.linalg.norm(x))):
            return {"x": x_new, "obj": qp_obj(Q, c, x_new), "success": True, "iters": it}
        t_new = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t * t))
        y = x_new + ((t - 1.0) / t_new) * (x_new - x)
        x = x_new
        t = t_new
    return {"x": x, "obj": qp_obj(Q, c, x), "success": False, "iters": max_iter}


def solve_qp_admm(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, rho: float | None = None, max_iter: int = 600, tol: float = 1e-6) -> dict:
    """OSQP-style ADMM with Cholesky pre-factorization of (Q + rho I)."""
    n = len(c)
    if rho is None:
        eigs = np.linalg.eigvalsh(Q)
        rho = float(np.sqrt(eigs[0] * eigs[-1]))
    L = np.linalg.cholesky(Q + rho * np.eye(n))
    z = np.zeros(n, dtype=np.float64)
    u = np.zeros(n, dtype=np.float64)
    for it in range(1, max_iter + 1):
        rhs = rho * (z - u) - c
        x = np.linalg.solve(L.T, np.linalg.solve(L, rhs))
        z_new = np.clip(x + u, lb, ub)
        u = u + x - z_new
        rp = float(np.linalg.norm(x - z_new))
        rd = float(rho * np.linalg.norm(z_new - z))
        z = z_new
        if rp < tol and rd < tol:
            return {"x": z, "obj": qp_obj(Q, c, z), "success": True, "iters": it}
    return {"x": z, "obj": qp_obj(Q, c, z), "success": False, "iters": max_iter}


def solve_qp_ipm(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, max_iter: int = 50, tol: float = 1e-9) -> dict:
    """Primal-Dual Interior-Point Method for box-constrained QP (s_l = x - lb > 0, s_u = ub - x > 0)."""
    n = len(c)
    x = 0.5 * (lb + ub)
    sl = np.maximum(x - lb, 1e-2)
    su = np.maximum(ub - x, 1e-2)
    zl = np.ones(n, dtype=np.float64)
    zu = np.ones(n, dtype=np.float64)
    for it in range(1, max_iter + 1):
        rd = Q @ x + c - zl + zu
        mu = float((np.dot(sl, zl) + np.dot(su, zu)) / (2.0 * n))
        if max(float(np.linalg.norm(rd)) / (1.0 + float(np.linalg.norm(c))), mu) < tol:
            return {"x": np.clip(x, lb, ub), "obj": qp_obj(Q, c, np.clip(x, lb, ub)), "success": True, "iters": it}
        sigma = 0.15
        H = Q + np.diag(zl / sl + zu / su)
        rhs = -rd - (zl - sigma * mu / sl) + (zu - sigma * mu / su)
        dx = np.linalg.solve(H, rhs)
        dsl = dx
        dsu = -dx
        dzl = (sigma * mu - sl * zl - zl * dsl) / sl
        dzu = (sigma * mu - su * zu - zu * dsu) / su
        alpha = 1.0
        for v, dv in ((sl, dsl), (su, dsu), (zl, dzl), (zu, dzu)):
            neg = dv < 0
            if np.any(neg):
                alpha = min(alpha, 0.99 * float(np.min(-v[neg] / dv[neg])))
        x = x + alpha * dx
        sl = np.maximum(x - lb, 1e-14)
        su = np.maximum(ub - x, 1e-14)
        zl = np.maximum(zl + alpha * dzl, 1e-14)
        zu = np.maximum(zu + alpha * dzu, 1e-14)
    xc = np.clip(x, lb, ub)
    return {"x": xc, "obj": qp_obj(Q, c, xc), "success": False, "iters": max_iter}
