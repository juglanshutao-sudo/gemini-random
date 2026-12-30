import numpy as np

def _thomas_solve(a, b, c, d):
    # Solve tridiagonal system with sub-diag a, diag b, super-diag c, rhs d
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
    r = alpha * dt / (dx * dx)
    un = u.copy()
    un[1:-1, 1:-1] = u[1:-1, 1:-1] + r * (
        u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4.0 * u[1:-1, 1:-1]
    )
    if dirichlet_mask is not None and dirichlet_val is not None:
        un[dirichlet_mask] = dirichlet_val[dirichlet_mask]
    return un

def step_adi_crank_nicolson(u, alpha, dt, dx=1.0, dirichlet_mask=None, dirichlet_val=None):
    # Peaceman-Rachford ADI Crank-Nicolson (unconditionally stable, O(dt^2 + dx^2))
    ny, nx = u.shape
    r = 0.5 * alpha * dt / (dx * dx)
    u_half = u.copy()
    # Half-step 1: implicit in x, explicit in y
    m = nx - 2
    if m > 0:
        a = np.full(m, -r)
        b = np.full(m, 1.0 + 2.0 * r)
        c = np.full(m, -r)
        a[0] = 0.0
        c[-1] = 0.0
        for j in range(1, ny - 1):
            rhs = u[j, 1:-1] + r * (u[j + 1, 1:-1] - 2.0 * u[j, 1:-1] + u[j - 1, 1:-1])
            rhs[0] += r * u[j, 0]
            rhs[-1] += r * u[j, -1]
            u_half[j, 1:-1] = _thomas_solve(a, b, c, rhs)
    if dirichlet_mask is not None and dirichlet_val is not None:
        u_half[dirichlet_mask] = dirichlet_val[dirichlet_mask]

    # Half-step 2: implicit in y, explicit in x
    un = u_half.copy()
    my = ny - 2
    if my > 0:
        a = np.full(my, -r)
        b = np.full(my, 1.0 + 2.0 * r)
        c = np.full(my, -r)
        a[0] = 0.0
        c[-1] = 0.0
        for i in range(1, nx - 1):
            rhs = u_half[1:-1, i] + r * (u_half[1:-1, i + 1] - 2.0 * u_half[1:-1, i] + u_half[1:-1, i - 1])
            rhs[0] += r * u_half[0, i]
            rhs[-1] += r * u_half[-1, i]
            un[1:-1, i] = _thomas_solve(a, b, c, rhs)
    if dirichlet_mask is not None and dirichlet_val is not None:
        un[dirichlet_mask] = dirichlet_val[dirichlet_mask]
    return un

def cfl_number(alpha, dt, dx=1.0):
    return float(alpha * dt / (dx * dx))
