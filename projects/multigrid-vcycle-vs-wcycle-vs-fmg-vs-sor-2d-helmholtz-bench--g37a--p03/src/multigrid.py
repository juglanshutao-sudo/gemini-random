import numpy as np

_RB_MASK_CACHE = {}


def _get_rb_masks(nx: int, ny: int):
    key = (nx, ny)
    if key not in _RB_MASK_CACHE:
        ii, jj = np.indices((nx - 2, ny - 2))
        red = ((ii + jj) % 2) == 0
        _RB_MASK_CACHE[key] = (red, ~red)
    return _RB_MASK_CACHE[key]


def _validate_mg_inputs(f: np.ndarray, h: float, sigma: float):
    if sigma < 0.0:
        raise ValueError("sigma must be >= 0 for SPD shifted-Laplacian multigrid")
    if h <= 0.0:
        raise ValueError("Grid spacing h must be > 0")
    if f.ndim != 2 or f.shape[0] != f.shape[1]:
        raise ValueError("Multigrid requires a square 2D grid")
    n = f.shape[0]
    if (n - 1) & (n - 2) != 0 or n < 5:
        raise ValueError("Grid size n must be 2^k + 1 >= 5")


def make_helmholtz_2d(n: int, sigma: float = 4.0, seed: int = 42):
    if sigma < 0.0:
        raise ValueError("sigma must be >= 0")
    if (n - 1) & (n - 2) != 0 or n < 5:
        raise ValueError("Grid size n must be 2^k + 1 >= 5")
    h = 1.0 / (n - 1)
    x = np.linspace(0.0, 1.0, n)
    X, Y = np.meshgrid(x, x, indexing="ij")
    rng = np.random.default_rng(seed)
    c1, c2 = 1.0 + 0.3 * rng.random(), 0.7 + 0.3 * rng.random()
    u_exact = c1 * np.sin(np.pi * X) * np.sin(np.pi * Y) + c2 * np.sin(3 * np.pi * X) * np.sin(2 * np.pi * Y)
    f = (
        c1 * (2.0 * np.pi ** 2 + sigma) * np.sin(np.pi * X) * np.sin(np.pi * Y)
        + c2 * (13.0 * np.pi ** 2 + sigma) * np.sin(3 * np.pi * X) * np.sin(2 * np.pi * Y)
    )
    f[0, :] = f[-1, :] = f[:, 0] = f[:, -1] = 0.0
    return f, u_exact, h, sigma


def residual_2d(u: np.ndarray, f: np.ndarray, h: float, sigma: float) -> np.ndarray:
    r = np.zeros_like(u)
    inv_h2 = 1.0 / (h * h)
    r[1:-1, 1:-1] = f[1:-1, 1:-1] - (
        (4.0 * inv_h2 + sigma) * u[1:-1, 1:-1]
        - inv_h2 * (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:])
    )
    return r


def rb_gs_smooth(u: np.ndarray, f: np.ndarray, h: float, sigma: float, steps: int = 2, omega: float = 1.0):
    inv_h2 = 1.0 / (h * h)
    denom = 4.0 * inv_h2 + sigma
    if abs(denom) < 1e-15:
        raise ValueError("Degenerate diagonal stencil coefficient")
    red, black = _get_rb_masks(u.shape[0], u.shape[1])
    inner = u[1:-1, 1:-1]
    rhs = f[1:-1, 1:-1]
    for _ in range(steps):
        nb = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * inv_h2
        upd = (rhs + nb) / denom
        inner[red] = (1.0 - omega) * inner[red] + omega * upd[red]
        nb = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * inv_h2
        upd = (rhs + nb) / denom
        inner[black] = (1.0 - omega) * inner[black] + omega * upd[black]
    return u


def restrict_full_weight(r: np.ndarray) -> np.ndarray:
    nc = (r.shape[0] - 1) // 2 + 1
    rc = np.zeros((nc, nc), dtype=np.float64)
    rc[1:-1, 1:-1] = (
        4.0 * r[2:-1:2, 2:-1:2]
        + 2.0 * (r[1:-2:2, 2:-1:2] + r[3::2, 2:-1:2] + r[2:-1:2, 1:-2:2] + r[2:-1:2, 3::2])
        + (r[1:-2:2, 1:-2:2] + r[1:-2:2, 3::2] + r[3::2, 1:-2:2] + r[3::2, 3::2])
    ) / 16.0
    return rc


def prolong_bilinear(ec: np.ndarray) -> np.ndarray:
    nf = (ec.shape[0] - 1) * 2 + 1
    ef = np.zeros((nf, nf), dtype=np.float64)
    ef[0::2, 0::2] = ec
    ef[1::2, 0::2] = 0.5 * (ec[:-1, :] + ec[1:, :])
    ef[0::2, 1::2] = 0.5 * (ec[:, :-1] + ec[:, 1:])
    ef[1::2, 1::2] = 0.25 * (ec[:-1, :-1] + ec[:-1, 1:] + ec[1:, :-1] + ec[1:, 1:])
    return ef


def mg_cycle(u: np.ndarray, f: np.ndarray, h: float, sigma: float, gamma: int = 1, nu1: int = 2, nu2: int = 2):
    n = u.shape[0]
    if n <= 5:
        rb_gs_smooth(u, f, h, sigma, steps=25, omega=1.0)
        return u
    rb_gs_smooth(u, f, h, sigma, steps=nu1, omega=1.0)
    r = residual_2d(u, f, h, sigma)
    rc = restrict_full_weight(r)
    ec = np.zeros_like(rc)
    for _ in range(gamma):
        mg_cycle(ec, rc, 2.0 * h, sigma, gamma=gamma, nu1=nu1, nu2=nu2)
    u += prolong_bilinear(ec)
    rb_gs_smooth(u, f, h, sigma, steps=nu2, omega=1.0)
    return u


def solve_vcycle(f: np.ndarray, h: float, sigma: float, tol: float = 1e-8, max_iter: int = 40):
    _validate_mg_inputs(f, h, sigma)
    u = np.zeros_like(f)
    r0 = max(float(np.linalg.norm(f)), 1e-15)
    rel = 0.0
    for it in range(1, max_iter + 1):
        mg_cycle(u, f, h, sigma, gamma=1)
        rel = float(np.linalg.norm(residual_2d(u, f, h, sigma)) / r0)
        if rel <= tol:
            return u, it, rel
    return u, max_iter, rel


def solve_wcycle(f: np.ndarray, h: float, sigma: float, tol: float = 1e-8, max_iter: int = 40):
    _validate_mg_inputs(f, h, sigma)
    u = np.zeros_like(f)
    r0 = max(float(np.linalg.norm(f)), 1e-15)
    rel = 0.0
    for it in range(1, max_iter + 1):
        mg_cycle(u, f, h, sigma, gamma=2)
        rel = float(np.linalg.norm(residual_2d(u, f, h, sigma)) / r0)
        if rel <= tol:
            return u, it, rel
    return u, max_iter, rel


def _fmg_init(f: np.ndarray, h: float, sigma: float) -> np.ndarray:
    n = f.shape[0]
    if n <= 5:
        u = np.zeros_like(f)
        rb_gs_smooth(u, f, h, sigma, steps=25, omega=1.0)
        return u
    fc = restrict_full_weight(f)
    uc = _fmg_init(fc, 2.0 * h, sigma)
    u = prolong_bilinear(uc)
    mg_cycle(u, f, h, sigma, gamma=1)
    return u


def solve_fmg(f: np.ndarray, h: float, sigma: float, tol: float = 1e-8, max_iter: int = 40):
    _validate_mg_inputs(f, h, sigma)
    u = _fmg_init(f, h, sigma)
    r0 = max(float(np.linalg.norm(f)), 1e-15)
    rel = float(np.linalg.norm(residual_2d(u, f, h, sigma)) / r0)
    if rel <= tol:
        return u, 1, rel
    for it in range(2, max_iter + 1):
        mg_cycle(u, f, h, sigma, gamma=1)
        rel = float(np.linalg.norm(residual_2d(u, f, h, sigma)) / r0)
        if rel <= tol:
            return u, it, rel
    return u, max_iter, rel


def solve_rb_sor(f: np.ndarray, h: float, sigma: float, tol: float = 1e-8, max_iter: int = 1200):
    _validate_mg_inputs(f, h, sigma)
    # Exact Helmholtz-adjusted Jacobi spectral radius: 4 cos(pi*h) / (4 + sigma*h^2)
    rho_j = (4.0 * np.cos(np.pi * h)) / (4.0 + sigma * h * h)
    omega = 2.0 / (1.0 + np.sqrt(max(1.0 - rho_j * rho_j, 1e-12)))
    u = np.zeros_like(f)
    r0 = max(float(np.linalg.norm(f)), 1e-15)
    rel = 1.0
    for it in range(1, max_iter + 1):
        rb_gs_smooth(u, f, h, sigma, steps=1, omega=omega)
        rel = float(np.linalg.norm(residual_2d(u, f, h, sigma)) / r0)
        if rel <= tol:
            return u, it, rel
    return u, max_iter, rel


SOLVERS = {
    "MG V-Cycle": solve_vcycle,
    "MG W-Cycle": solve_wcycle,
    "Full Multigrid (FMG)": solve_fmg,
    "Optimal RB-SOR": solve_rb_sor,
}
