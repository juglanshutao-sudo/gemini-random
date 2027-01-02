"""Nonlinear Least Squares V2: Armijo Gauss-Newton vs LM vs TRF vs Dogbox with symmetric wrapped evaluation counters."""
import numpy as np
from scipy.optimize import least_squares

def make_exp_decay_data(n: int = 80, noise: float = 0.02, seed: int = 0):
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 4.0, n)
    theta_true = np.array([2.5, 1.2, 0.4])
    y = theta_true[0] * np.exp(-theta_true[1] * t) + theta_true[2] + rng.normal(0.0, noise, size=n)
    def res(p):
        return p[0] * np.exp(-np.clip(p[1], -10.0, 20.0) * t) + p[2] - y
    def jac(p):
        e = np.exp(-np.clip(p[1], -10.0, 20.0) * t)
        return np.column_stack([e, -p[0] * t * e, np.ones_like(t)])
    return res, jac, theta_true

def make_rosenbrock_nls(scale: float = 10.0):
    """High-curvature nonlinear least squares: r(x) = [scale*(x1 - x0^2), 1 - x0], optimum x* = [1, 1]."""
    theta_true = np.array([1.0, 1.0])
    def res(p):
        return np.array([scale * (p[1] - p[0] * p[0]), 1.0 - p[0]], dtype=float)
    def jac(p):
        return np.array([[-2.0 * scale * p[0], scale], [-1.0, 0.0]], dtype=float)
    return res, jac, theta_true

def run_gauss_newton(res_fn, x0, jac_fn=None, max_iter: int = 80, tol: float = 1e-8) -> dict:
    """Pure Gauss-Newton with Armijo backtracking that rejects uphill steps."""
    x = np.array(x0, dtype=float)
    r = res_fn(x)
    c0 = 0.5 * float(r @ r)
    njev = 0
    for _ in range(max_iter):
        if jac_fn is not None:
            J = jac_fn(x)
            njev += 1
        else:
            J = np.zeros((len(r), len(x)))
            for j in range(len(x)):
                h = 1e-6 * max(abs(x[j]), 1.0)
                xp = x.copy(); xp[j] += h
                J[:, j] = (res_fn(xp) - r) / h
            njev += 1
        g = J.T @ r
        if np.linalg.norm(g) < tol:
            break
        H = J.T @ J + 1e-10 * np.eye(len(x))
        try:
            dx = -np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            break
        slope = float(g @ dx)
        if slope >= 0.0:
            break
        alpha = 1.0
        accepted = False
        for _ls in range(12):
            xn = x + alpha * dx
            rn = res_fn(xn)
            cn = 0.5 * float(rn @ rn)
            if np.isfinite(cn) and cn <= c0 + 1e-4 * alpha * slope:
                x, r, c0 = xn, rn, cn
                accepted = True
                break
            alpha *= 0.5
        if not accepted or np.linalg.norm(alpha * dx) < tol:
            break
    return {"x": x, "cost": c0, "njev": njev}

def run_solver_instrumented(method: str, res_fn, x0, jac_fn=None, bounds=(-np.inf, np.inf), max_nfev: int = 200) -> dict:
    """Symmetrically wraps res_fn and jac_fn so every solver reports exact wrapped call counts."""
    counts = {"res_calls": 0, "jac_calls": 0}
    def w_res(p):
        counts["res_calls"] += 1
        return res_fn(p)
    w_jac = None
    if jac_fn is not None:
        def w_jac(p):
            counts["jac_calls"] += 1
            return jac_fn(p)
    if method == "gauss_newton":
        out = run_gauss_newton(w_res, x0, jac_fn=w_jac, max_iter=80)
        return {"x": out["x"], "cost": out["cost"], "res_calls": counts["res_calls"], "jac_calls": counts["jac_calls"]}
    if method == "lm":
        out = least_squares(w_res, x0, jac=w_jac if w_jac is not None else "2-point", method="lm", max_nfev=max_nfev)
    else:
        out = least_squares(w_res, x0, jac=w_jac if w_jac is not None else "2-point", method=method, bounds=bounds, max_nfev=max_nfev)
    return {"x": out.x, "cost": float(out.cost), "res_calls": counts["res_calls"], "jac_calls": counts["jac_calls"]}
