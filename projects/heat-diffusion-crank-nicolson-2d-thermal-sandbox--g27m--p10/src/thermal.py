import math
import numpy as np

def _validate_params(alpha, dt, dx):
    if not (math.isfinite(alpha) and math.isfinite(dt) and math.isfinite(dx)):
        raise ValueError("alpha, dt, dx must be finite")
    if dx <= 0.0:
        raise ValueError("dx must be > 0")
    if dt < 0.0 or alpha < 0.0:
        raise ValueError("alpha and dt must be >= 0")

def _thomas_solve(a, b, c, d):
    n = len(b)
    cp = np.empty(n, dtype=float)
    dp = np.empty(n, dtype=float)
    cp[0] = c[0] / b[0] if n > 1 else 0.0
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        denom = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / denom if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / denom
    x = np.empty(n, dtype=float)
    x[n - 1] = dp[n - 1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x

def step_ftcs(u, alpha, dt, dx=1.0, dirichlet_mask=None, dirichlet_val=None):
    _validate_params(alpha, dt, dx)
    r = alpha * dt / (dx * dx)
    un = u.copy()
    un[1:-1, 1:-1] = u[1:-1, 1:-1] + r * (
        u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4.0 * u[1:-1, 1:-1]
    )
    if dirichlet_mask is not None and dirichlet_val is not None:
        un[dirichlet_mask] = dirichlet_val[dirichlet_mask]
    return un

def step_adi_crank_nicolson(u, alpha, dt, dx=1.0, dirichlet_mask=None, dirichlet_val=None):
    _validate_params(alpha, dt, dx)
    ny, nx = u.shape
    r = 0.5 * alpha * dt / (dx * dx)
    u_cur = u.copy()
    if dirichlet_mask is not None and dirichlet_val is not None:
        u_cur[dirichlet_mask] = dirichlet_val[dirichlet_mask]
    u_half = u_cur.copy()
    m = nx - 2
    if m > 0:
        for j in range(1, ny - 1):
            a = np.full(m, -r); b = np.full(m, 1.0 + 2.0 * r); c = np.full(m, -r)
            a[0] = 0.0; c[-1] = 0.0
            rhs = u_cur[j, 1:-1] + r * (u_cur[j + 1, 1:-1] - 2.0 * u_cur[j, 1:-1] + u_cur[j - 1, 1:-1])
            rhs[0] += r * u_cur[j, 0]; rhs[-1] += r * u_cur[j, -1]
            if dirichlet_mask is not None and dirichlet_val is not None:
                for idx in range(m):
                    if dirichlet_mask[j, idx + 1]:
                        a[idx] = 0.0; b[idx] = 1.0; c[idx] = 0.0
                        rhs[idx] = dirichlet_val[j, idx + 1]
            u_half[j, 1:-1] = _thomas_solve(a, b, c, rhs)
    un = u_half.copy()
    my = ny - 2
    if my > 0:
        for i in range(1, nx - 1):
            a = np.full(my, -r); b = np.full(my, 1.0 + 2.0 * r); c = np.full(my, -r)
            a[0] = 0.0; c[-1] = 0.0
            rhs = u_half[1:-1, i] + r * (u_half[1:-1, i + 1] - 2.0 * u_half[1:-1, i] + u_half[1:-1, i - 1])
            rhs[0] += r * u_half[0, i]; rhs[-1] += r * u_half[-1, i]
            if dirichlet_mask is not None and dirichlet_val is not None:
                for idx in range(my):
                    if dirichlet_mask[idx + 1, i]:
                        a[idx] = 0.0; b[idx] = 1.0; c[idx] = 0.0
                        rhs[idx] = dirichlet_val[idx + 1, i]
            un[1:-1, i] = _thomas_solve(a, b, c, rhs)
    return un

def cfl_number(alpha, dt, dx=1.0):
    _validate_params(alpha, dt, dx)
    return float(alpha * dt / (dx * dx))
