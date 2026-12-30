"""Stiff chemical kinetics and oscillator ODE benchmark core."""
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
    def _rhs(t: float, y: np.ndarray) -> np.ndarray:
        return np.array([y[1], mu * (1.0 - y[0] ** 2) * y[1] - y[0]], dtype=float)
    return _rhs


def vdp_jac(mu: float):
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
    max_nfev_guard: int | None = None,
    repeats: int = 3,
) -> dict:
    if rtol <= 0 or atol <= 0:
        raise ValueError("rtol and atol must be positive")
    if method not in {"RK45", "DOP853", "BDF", "Radau"}:
        raise ValueError(f"Unsupported ODE method: {method}")
    y0 = np.asarray(y0, dtype=float)
    if not np.all(np.isfinite(y0)):
        raise ValueError("y0 must be finite")

    use_jac = jac if method in {"BDF", "Radau"} else None

    def _invoke():
        kwargs = dict(method=method, rtol=rtol, atol=atol)
        if use_jac is not None:
            kwargs["jac"] = use_jac
        if t_eval is not None:
            kwargs["t_eval"] = t_eval
        return solve_ivp(rhs, t_span, y0, **kwargs)

    # Warmup once, then time median
    sol = _invoke()
    times_ms = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        sol = _invoke()
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    return {
        "method": method,
        "success": bool(sol.success),
        "message": str(sol.message),
        "nfev": int(sol.nfev),
        "njev": int(sol.njev),
        "nlu": int(sol.nlu),
        "total_work": int(sol.nfev + 3 * sol.njev + sol.nlu),
        "time_ms_median": float(np.median(times_ms)),
        "t": sol.t,
        "y": sol.y,
    }
