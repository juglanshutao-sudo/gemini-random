import math
import numpy as np


def chirikov_orbit(p0: float, th0: float, K: float = 0.971635, steps: int = 2000) -> np.ndarray:
    """Area-preserving Chirikov Standard Map on [0, 2*pi)^2."""
    if steps < 1:
        raise ValueError("steps must be >= 1")
    twopi = 2.0 * math.pi
    pts = np.empty((steps, 2), dtype=np.float64)
    p, th = float(p0) % twopi, float(th0) % twopi
    for i in range(steps):
        p = (p + K * math.sin(th)) % twopi
        th = (th + p) % twopi
        pts[i, 0] = th
        pts[i, 1] = p
    return pts


def chirikov_jacobian_det(th: float, K: float = 0.971635) -> float:
    """Symplectic area-preservation check: det(J) must equal 1.0 identically."""
    J = np.array([[1.0 + K * math.cos(th), 1.0], [K * math.cos(th), 1.0]], dtype=np.float64)
    return float(np.linalg.det(J))


def tinkerbell_orbit(x0: float = -0.72, y0: float = -0.64, a: float = 0.9, b: float = -0.6013,
                     c: float = 2.0, d: float = 0.5, steps: int = 2000) -> np.ndarray:
    if steps < 1:
        raise ValueError("steps must be >= 1")
    pts = np.empty((steps, 2), dtype=np.float64)
    x, y = float(x0), float(y0)
    for i in range(steps):
        xn = x * x - y * y + a * x + b * y
        yn = 2.0 * x * y + c * x + d * y
        if not (math.isfinite(xn) and math.isfinite(yn)) or abs(xn) > 1e6 or abs(yn) > 1e6:
            return pts[:i]
        x, y = xn, yn
        pts[i, 0] = x
        pts[i, 1] = y
    return pts


def lozi_orbit(x0: float = 0.1, y0: float = 0.0, a: float = 1.7, b: float = 0.5, steps: int = 2000) -> np.ndarray:
    if steps < 1:
        raise ValueError("steps must be >= 1")
    pts = np.empty((steps, 2), dtype=np.float64)
    x, y = float(x0), float(y0)
    for i in range(steps):
        xn = 1.0 - a * abs(x) + y
        yn = b * x
        if not (math.isfinite(xn) and math.isfinite(yn)) or abs(xn) > 1e6:
            return pts[:i]
        x, y = xn, yn
        pts[i, 0] = x
        pts[i, 1] = y
    return pts
