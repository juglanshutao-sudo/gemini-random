"""Nonlinear Least Squares: Gauss-Newton (damped), Levenberg-Marquardt (SciPy lm), TRF, Dogbox."""
import numpy as np
from scipy.optimize import least_squares

def make_exp_decay_data(seed: int, noise: float = 0.02):
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 4.0, 60)
    theta_true = np.array([2.5, 1.3, 0.4])
    y_clean = theta_true[0] * np.exp(-theta_true[1] * t) + theta_true[2]
    y = y_clean + rng.normal(0.0, noise, size=len(t))
    def res(p): return p[0] * np.exp(-p[1] * t) + p[2] - y
    def jac(p):
        e = np.exp(-p[1] * t)
        return np.c_[e, -p[0] * t * e, np.ones_like(t)]
    return res, jac, theta_true

def make_gaussian_peak_data(seed: int, noise: float = 0.03):
    rng = np.random.default_rng(seed)
    t = np.linspace(-3.0, 3.0, 70)
    theta_true = np.array([1.8, -0.7, 0.6, 1.2, 0.9, 0.5])
    def model(p):
        return p[0] * np.exp(-0.5 * ((t - p[1]) / p[2]) ** 2) + p[3] * np.exp(-0.5 * ((t - p[4]) / p[5]) ** 2)
    y = model(theta_true) + rng.normal(0.0, noise, size=len(t))
    def res(p): return model(p) - y
    return res, None, theta_true

def run_gauss_newton(res_fn, jac_fn, x0: np.ndarray, max_iter: int = 80) -> dict:
    x = np.array(x0, dtype=float)
    nfev = 0
    for _ in range(max_iter):
        r = res_fn(x); nfev += 1
        if jac_fn is not None:
            J = jac_fn(x)
        else:
            eps = 1e-6
            J = np.zeros((len(r), len(x)))
            for j in range(len(x)):
                xp = x.copy(); xp[j] += eps
                J[:, j] = (res_fn(xp) - r) / eps; nfev += 1
        H = J.T @ J + 1e-8 * np.eye(len(x))
        g = J.T @ r
        try:
            dx = -np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            break
        # Backtracking line search
        c0 = 0.5 * float(r @ r)
        alpha = 1.0
        for _bt in range(10):
            rn = res_fn(x + alpha * dx); nfev += 1
            if 0.5 * float(rn @ rn) <= c0:
                break
            alpha *= 0.5
        x = x + alpha * dx
        if float(np.linalg.norm(alpha * dx)) < 1e-8:
            break
    return {"x": x, "nfev": nfev, "cost": 0.5 * float(res_fn(x) @ res_fn(x))}

def run_scipy_nls(method: str, res_fn, jac_fn, x0: np.ndarray) -> dict:
    kw = {"jac": jac_fn} if jac_fn is not None else {}
    out = least_squares(res_fn, x0, method=method, max_nfev=300, **kw)
    return {"x": out.x, "nfev": int(out.nfev), "cost": float(out.cost)}
