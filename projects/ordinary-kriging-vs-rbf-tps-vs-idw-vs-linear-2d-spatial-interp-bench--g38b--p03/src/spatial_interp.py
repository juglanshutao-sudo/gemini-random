import math
import numpy as np
from scipy.spatial.distance import cdist
from scipy.spatial import QhullError
from scipy.interpolate import LinearNDInterpolator


def _validate_inputs(pts: np.ndarray, vals: np.ndarray, query: np.ndarray):
    pts = np.asarray(pts, dtype=np.float64)
    vals = np.asarray(vals, dtype=np.float64)
    query = np.asarray(query, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or pts.shape[0] < 4:
        raise ValueError("pts must have shape (M, 2) with M >= 4")
    if vals.ndim != 1 or vals.shape[0] != pts.shape[0]:
        raise ValueError("vals must be 1D matching pts")
    if query.ndim != 2 or query.shape[1] != 2:
        raise ValueError("query must have shape (Q, 2)")
    if not (np.all(np.isfinite(pts)) and np.all(np.isfinite(vals)) and np.all(np.isfinite(query))):
        raise ValueError("Inputs contain NaN or Inf")
    return pts, vals, query


def _matern32_cov(d: np.ndarray, ell: float = 0.35, sill: float = 1.0) -> np.ndarray:
    s = np.sqrt(3.0) * d / ell
    return sill * (1.0 + s) * np.exp(-s)


def interp_ordinary_kriging(pts: np.ndarray, vals: np.ndarray, query: np.ndarray, ell: float = 0.35, nugget: float = 2.25e-4) -> np.ndarray:
    pts, vals, query = _validate_inputs(pts, vals, query)
    if not (math.isfinite(ell) and ell > 0.0):
        raise ValueError("ell must be finite > 0")
    if not (math.isfinite(nugget) and nugget >= 0.0):
        raise ValueError("nugget must be finite >= 0")
    m = pts.shape[0]
    D = cdist(pts, pts)
    K = _matern32_cov(D, ell=ell) + nugget * np.eye(m)
    A = np.ones((m + 1, m + 1), dtype=np.float64)
    A[:m, :m] = K
    A[m, m] = 0.0
    rhs = np.zeros(m + 1, dtype=np.float64)
    rhs[:m] = vals
    try:
        w = np.linalg.solve(A, rhs)
    except np.linalg.LinAlgError:
        w = np.linalg.lstsq(A, rhs, rcond=None)[0]
    Dq = cdist(query, pts)
    Kq = _matern32_cov(Dq, ell=ell)
    return Kq @ w[:m] + w[m]


def interp_rbf_tps(pts: np.ndarray, vals: np.ndarray, query: np.ndarray, reg: float = 2.25e-4) -> np.ndarray:
    pts, vals, query = _validate_inputs(pts, vals, query)
    if not (math.isfinite(reg) and reg >= 0.0):
        raise ValueError("reg must be finite >= 0")
    m = pts.shape[0]
    D = cdist(pts, pts)
    with np.errstate(divide="ignore", invalid="ignore"):
        Phi = np.where(D > 0.0, (D ** 2) * np.log(D), 0.0)
    P = np.column_stack([np.ones(m), pts])
    A = np.zeros((m + 3, m + 3), dtype=np.float64)
    A[:m, :m] = Phi + reg * np.eye(m)
    A[:m, m:] = P
    A[m:, :m] = P.T
    rhs = np.zeros(m + 3, dtype=np.float64)
    rhs[:m] = vals
    try:
        sol = np.linalg.solve(A, rhs)
    except np.linalg.LinAlgError:
        sol = np.linalg.lstsq(A, rhs, rcond=None)[0]
    Dq = cdist(query, pts)
    with np.errstate(divide="ignore", invalid="ignore"):
        Phi_q = np.where(Dq > 0.0, (Dq ** 2) * np.log(Dq), 0.0)
    Pq = np.column_stack([np.ones(query.shape[0]), query])
    return Phi_q @ sol[:m] + Pq @ sol[m:]


def interp_idw(pts: np.ndarray, vals: np.ndarray, query: np.ndarray, power: float = 2.0, eps: float = 1e-10) -> np.ndarray:
    pts, vals, query = _validate_inputs(pts, vals, query)
    if not (math.isfinite(power) and power > 0.0):
        raise ValueError("power must be finite > 0")
    if not (math.isfinite(eps) and eps >= 0.0):
        raise ValueError("eps must be finite >= 0")
    Dq = cdist(query, pts)
    exact = Dq == 0.0
    if np.any(exact):
        out = np.empty(query.shape[0], dtype=np.float64)
        for i in range(query.shape[0]):
            hits = np.flatnonzero(exact[i])
            if hits.size > 0:
                out[i] = float(np.mean(vals[hits]))
            else:
                w = 1.0 / ((Dq[i] + eps) ** power)
                out[i] = float((w @ vals) / np.sum(w))
        return out
    w = 1.0 / ((Dq + eps) ** power)
    return (w @ vals) / np.sum(w, axis=1)


def interp_delaunay_linear(pts: np.ndarray, vals: np.ndarray, query: np.ndarray) -> np.ndarray:
    pts, vals, query = _validate_inputs(pts, vals, query)
    try:
        f = LinearNDInterpolator(pts, vals, fill_value=float(np.mean(vals)))
    except QhullError as exc:
        raise ValueError("Collinear or degenerate sample points for Delaunay triangulation") from exc
    return f(query)


def make_terrain_field(m_samples: int, seed: int, grid_n: int = 25):
    if m_samples < 4:
        raise ValueError("m_samples must be >= 4")
    rng = np.random.default_rng(seed)
    c1 = rng.uniform(0.2, 0.4, size=2)
    c2 = rng.uniform(0.6, 0.8, size=2)
    ang = rng.uniform(0.0, np.pi)
    ca, sa = np.cos(ang), np.sin(ang)

    def truth(xy: np.ndarray) -> np.ndarray:
        x, y = xy[:, 0], xy[:, 1]
        u = ca * (x - 0.5) + sa * (y - 0.5)
        v = -sa * (x - 0.5) + ca * (y - 0.5)
        return (
            1.2 * np.exp(-((x - c1[0]) ** 2 + (y - c1[1]) ** 2) / 0.05)
            - 0.9 * np.exp(-((x - c2[0]) ** 2 + (y - c2[1]) ** 2) / 0.07)
            + 0.45 * np.sin(2.0 * np.pi * u) * np.cos(np.pi * v)
        )

    corners = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    interior = rng.uniform(0.02, 0.98, size=(m_samples - 4, 2))
    pts = np.vstack([corners, interior])
    vals = truth(pts) + 0.015 * rng.standard_normal(m_samples)

    g = np.linspace(0.05, 0.95, grid_n)
    gx, gy = np.meshgrid(g, g)
    query = np.column_stack([gx.ravel(), gy.ravel()])
    q_true = truth(query)
    return pts, vals, query, q_true


SOLVERS = {
    "Ordinary Kriging": interp_ordinary_kriging,
    "Thin-Plate Spline (TPS)": interp_rbf_tps,
    "IDW (p=2)": interp_idw,
    "Delaunay Linear": interp_delaunay_linear,
}
