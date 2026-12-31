import math
import numpy as np


def iterate_henon(steps: int = 5000, a: float = 1.4, b: float = 0.3, x0: float = 0.1, y0: float = 0.1) -> np.ndarray:
    if steps <= 0:
        raise ValueError("steps must be > 0")
    if not all(math.isfinite(v) for v in (a, b, x0, y0)):
        raise ValueError("Non-finite parameter")
    pts = np.empty((steps, 2), dtype=np.float64)
    x, y = float(x0), float(y0)
    for i in range(steps):
        pts[i] = (x, y)
        nx = 1.0 - a * x * x + y
        ny = b * x
        if not (math.isfinite(nx) and math.isfinite(ny)) or abs(nx) > 1e6:
            raise ValueError("Hénon orbit diverged")
        x, y = nx, ny
    return pts


def iterate_ikeda(steps: int = 5000, u: float = 0.9, x0: float = 0.1, y0: float = 0.1) -> np.ndarray:
    if steps <= 0:
        raise ValueError("steps must be > 0")
    if not all(math.isfinite(v) for v in (u, x0, y0)):
        raise ValueError("Non-finite parameter")
    pts = np.empty((steps, 2), dtype=np.float64)
    x, y = float(x0), float(y0)
    for i in range(steps):
        pts[i] = (x, y)
        t = 0.4 - 6.0 / (1.0 + x * x + y * y)
        ct, st = math.cos(t), math.sin(t)
        nx = 1.0 + u * (x * ct - y * st)
        ny = u * (x * st + y * ct)
        if not (math.isfinite(nx) and math.isfinite(ny)) or abs(nx) > 1e9 or abs(ny) > 1e9:
            raise ValueError("Ikeda orbit diverged")
        x, y = nx, ny
    return pts


def integrate_arneodo(steps: int = 4000, dt: float = 0.01, a: float = -5.5, b: float = 3.5, c: float = -1.0) -> np.ndarray:
    if steps <= 0 or dt <= 0.0 or not all(math.isfinite(v) for v in (dt, a, b, c)):
        raise ValueError("steps, dt, and parameters a,b,c must be finite (steps,dt > 0)")
    def f(s):
        x, y, z = s
        return np.array([y, z, -a * x - b * y - z + c * (x ** 3)], dtype=np.float64)
    s = np.array([0.1, 0.0, 0.0], dtype=np.float64)
    out = np.empty((steps, 3), dtype=np.float64)
    for i in range(steps):
        out[i] = s
        k1 = f(s)
        k2 = f(s + 0.5 * dt * k1)
        k3 = f(s + 0.5 * dt * k2)
        k4 = f(s + dt * k3)
        s = s + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        if not np.all(np.isfinite(s)):
            raise ValueError("Arneodo trajectory diverged")
    return out


def henon_lyapunov(a: float = 1.4, b: float = 0.3, steps: int = 4000) -> float:
    if steps <= 0:
        raise ValueError("steps must be > 0")
    pts = iterate_henon(steps + 200, a=a, b=b)
    v = np.array([1.0, 0.0], dtype=np.float64)
    acc = 0.0
    for i in range(200, steps + 200):
        x = pts[i, 0]
        J = np.array([[-2.0 * a * x, 1.0], [b, 0.0]], dtype=np.float64)
        v = J @ v
        nrm = float(np.linalg.norm(v))
        acc += math.log(max(nrm, 1e-30))
        v /= max(nrm, 1e-30)
    return acc / steps
