"""Stiff chemical kinetics and Van der Pol ODE benchmark core (V2)."""
from __future__ import annotations
import time
import numpy as np
from scipy.integrate import solve_ivp


def robertson_rhs(t: float, y: np.ndarray) -> np.ndarray:
    y1, y2, y3 = y
    return np.array([
        -0.04 * y1 + 1e4 * y2 * y3,
        0.04 * y1 - 1e4 * y2 * y3 - 3e7 * (y2 ** 2),
        3e7 * (y2 ** 2),
    ], dtype=float)


def robertson_jac(t: float, y: np.ndarray) -> np.ndarray:
    y1, y2, y3 = y
    return np.array([
        [-0.04, 1e4 * y3, 1e4 * y2],
        [0.04, -1e4 * y3 - 6e7 * y2, -1e4 * y2],
        [0.0, 6e7 * y2, 0.0],
    ], dtype=float)


def vdp_rhs(mu: float):
    if not np.isfinite(mu) or mu <= 0:
        raise ValueError("mu must be positive finite")
    def _rhs(t: float, y: np.ndarray) -> np.ndarray:
        return np.array([y[1], mu * (1.0 - y[0] ** 2) * y[1] - y[0]], dtype=float)
    return _rhs


def vdp_jac(mu: float):
    if not np.isfinite(mu) or mu <= 0:
        raise ValueError("mu must be positive finite")
    def _jac(t: float, y: np.ndarray) -> np.ndarray:
        return np.array([
            [0.0, 1.0],
            [-2.0 * mu * y[0] * y[1] - 1.0, mu * (1.0 - y[0] ** 2)],
        ], dtype=float)
    return _jac


def run_solver(
    rhs,
    jac,
    t_span: tuple[float, float],
    y0: np.ndarray,
    method: str,
    rtol: float = 1e-5,
    atol: float = 1e-9,
    t_eval: np.ndarray | None = None,
    use_analytic_jac: bool = True,
    repeats: int = 7,
) -> dict:
    if rtol <= 0 or atol <= 0 or not (np.isfinite(rtol) and np.isfinite(atol)):
        raise ValueError("rtol and atol must be positive finite")
    if len(t_span) != 2 or not all(np.isfinite(v) for v in t_span) or t_span[1] <= t_span[0]:
        raise ValueError("t_span must be (t0, t1) with finite t1 > t0")
    if method not in {"RK45", "DOP853", "BDF", "Radau"}:
        raise ValueError(f"Unsupported ODE method: {method}")
    y0 = np.asarray(y0, dtype=float)
    if y0.ndim != 1 or y0.size == 0 or not np.all(np.isfinite(y0)):
        raise ValueError("y0 must be a non-empty finite 1D array")
    if repeats < 1:
        raise ValueError("repeats must be >= 1")

    use_jac = jac if (use_analytic_jac and method in {"BDF", "Radau"}) else None

    def _invoke():
        kwargs = dict(method=method, rtol=rtol, atol=atol)
        if use_jac is not None:
            kwargs["jac"] = use_jac
        if t_eval is not None:
            kwargs["t_eval"] = t_eval
        return solve_ivp(rhs, t_span, y0, **kwargs)

    sol = _invoke()  # Warmup
    times_ms = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        sol = _invoke()
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    dim = int(y0.size)
    return {
        "method": method,
        "analytic_jac": bool(use_jac is not None),
        "success": bool(sol.success),
        "message": str(sol.message),
        "nfev": int(sol.nfev),
        "njev": int(sol.njev),
        "nlu": int(sol.nlu),
        "total_work": int(sol.nfev + dim * sol.njev + sol.nlu),
        "time_ms_median": float(np.median(times_ms)),
        "time_ms_iqr": float(np.percentile(times_ms, 75) - np.percentile(times_ms, 25)),
        "t": sol.t,
        "y": sol.y,
    }
