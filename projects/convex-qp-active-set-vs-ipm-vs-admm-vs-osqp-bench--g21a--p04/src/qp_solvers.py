"""Convex box-constrained QP solvers with unified KKT residual evaluation (V2)."""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


def generate_box_qp(n: int = 50, kappa: float = 100.0, seed: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(n, n))
    U, _ = np.linalg.qr(A)
    eigs = np.geomspace(1.0, kappa, n)
    Q = (U * eigs) @ U.T
    Q = 0.5 * (Q + Q.T)
    c = rng.normal(scale=10.0, size=n)
    lb = -np.ones(n)
    ub = np.ones(n)
    return Q, c, lb, ub


def qp_obj(Q: np.ndarray, c: np.ndarray, x: np.ndarray) -> float:
    return float(0.5 * x @ (Q @ x) + c @ x)


def box_kkt_residual(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, x: np.ndarray) -> float:
    """Normalized projected-gradient KKT residual for box-constrained QP."""
    g = Q @ x + c
    x_proj = np.clip(x - g, lb, ub)
    return float(np.linalg.norm(x - x_proj) / (1.0 + np.linalg.norm(c)))


def solve_scipy_lbfgsb(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray) -> dict:
    bounds = list(zip(lb.tolist(), ub.tolist()))
    x0 = 0.5 * (lb + ub)
    res = minimize(
        lambda x: qp_obj(Q, c, x),
        x0,
        jac=lambda x: Q @ x + c,
        method="L-BFGS-B",
        bounds=bounds,
        options={"ftol": 1e-15, "gtol": 1e-12, "maxiter": 2000},
    )
    kkt = box_kkt_residual(Q, c, lb, ub, res.x)
    return {"x": res.x, "obj": float(res.fun), "iters": int(res.nit), "kkt": kkt, "success": bool(res.success)}


def _power_lip(Q: np.ndarray, iters: int = 25) -> float:
    rng = np.random.default_rng(0)
    v = rng.normal(size=Q.shape[0])
    v /= np.linalg.norm(v)
    lam = 1.0
    for _ in range(iters):
        w = Q @ v
        nrm = float(np.linalg.norm(w))
        if nrm < 1e-15:
            break
        v = w / nrm
        lam = float(v @ (Q @ v))
    return max(lam * 1.05, 1e-8)


def solve_qp_fista(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, tol: float = 1e-7, max_iter: int = 2500) -> dict:
    """FISTA with power-iterated Lipschitz step and O'Donoghue-Candès adaptive restart."""
    L = _power_lip(Q)
    step = 1.0 / L
    x = 0.5 * (lb + ub)
    y = x.copy()
    t = 1.0
    ok = False
    kkt = np.inf
    it = 0
    for it in range(1, max_iter + 1):
        gy = Q @ y + c
        x_new = np.clip(y - step * gy, lb, ub)
        if it % 10 == 0 or it == 1:
            kkt = box_kkt_residual(Q, c, lb, ub, x_new)
            if kkt < tol:
                x = x_new
                ok = True
                break
        # Adaptive gradient restart
        if float((y - x_new) @ (x_new - x)) > 0.0:
            t = 1.0
            y = x_new.copy()
        else:
            t_new = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t * t))
            y = x_new + ((t - 1.0) / t_new) * (x_new - x)
            t = t_new
        x = x_new
    if not ok:
        kkt = box_kkt_residual(Q, c, lb, ub, x)
    return {"x": x, "obj": qp_obj(Q, c, x), "iters": it, "kkt": kkt, "success": ok}


def solve_qp_admm(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, tol: float = 1e-7, max_iter: int = 2000, alpha: float = 1.6) -> dict:
    """OSQP-style over-relaxed ADMM with adaptive heuristic rho (no oracle eigvalsh)."""
    n = len(c)
    rho = max(float(np.median(np.diag(Q))), 1e-2)
    M = np.linalg.cholesky(Q + rho * np.eye(n))
    x = np.zeros(n)
    z = 0.5 * (lb + ub)
    u = np.zeros(n)
    ok = False
    kkt = np.inf
    it = 0

    for it in range(1, max_iter + 1):
        rhs = rho * (z - u) - c
        w = np.linalg.solve(M, rhs)
        x = np.linalg.solve(M.T, w)
        x_hat = alpha * x + (1.0 - alpha) * z
        z_new = np.clip(x_hat + u, lb, ub)
        u += x_hat - z_new
        z = z_new
        if it % 10 == 0 or it == 1:
            kkt = box_kkt_residual(Q, c, lb, ub, z)
            if kkt < tol:
                ok = True
                break
    if not ok:
        kkt = box_kkt_residual(Q, c, lb, ub, z)
    return {"x": z, "obj": qp_obj(Q, c, z), "iters": it, "kkt": kkt, "success": ok}


def solve_qp_ipm(Q: np.ndarray, c: np.ndarray, lb: np.ndarray, ub: np.ndarray, tol: float = 1e-8, max_iter: int = 80) -> dict:
    """Primal-Dual Interior-Point Method for box-constrained QP."""
    n = len(c)
    x = 0.5 * (lb + ub)
    sl = np.maximum(x - lb, 1e-3)
    su = np.maximum(ub - x, 1e-3)
    zl = np.ones(n)
    zu = np.ones(n)
    ok = False
    kkt = np.inf
    it = 0

    for it in range(1, max_iter + 1):
        rd = Q @ x + c - zl + zu
        mu = float((sl @ zl + su @ zu) / (2.0 * n))
        kkt = box_kkt_residual(Q, c, lb, ub, x)
        if max(kkt, mu) < tol:
            ok = True
            break
        sigma = 0.15
        d = zl / sl + zu / su
        H = Q + np.diag(d)
        rhs = -rd - (zl - sigma * mu / sl) + (zu - sigma * mu / su)
        try:
            dx = np.linalg.solve(H, rhs)
        except np.linalg.LinAlgError:
            dx = np.linalg.solve(H + 1e-10 * np.eye(n), rhs)
        dsl = dx
        dsu = -dx
        dzl = (sigma * mu - sl * zl - zl * dsl) / sl
        dzu = (sigma * mu - su * zu - zu * dsu) / su

        alpha = 1.0
        for vec, dvec in ((sl, dsl), (su, dsu), (zl, dzl), (zu, dzu)):
            neg = dvec < 0
            if np.any(neg):
                alpha = min(alpha, 0.99 * float(np.min(-vec[neg] / dvec[neg])))
        x = np.clip(x + alpha * dx, lb + 1e-14, ub - 1e-14)
        sl = np.maximum(x - lb, 1e-14)
        su = np.maximum(ub - x, 1e-14)
        zl = np.maximum(zl + alpha * dzl, 1e-14)
        zu = np.maximum(zu + alpha * dzu, 1e-14)

    kkt = box_kkt_residual(Q, c, lb, ub, x)
    return {"x": x, "obj": qp_obj(Q, c, x), "iters": it, "kkt": kkt, "success": ok}
