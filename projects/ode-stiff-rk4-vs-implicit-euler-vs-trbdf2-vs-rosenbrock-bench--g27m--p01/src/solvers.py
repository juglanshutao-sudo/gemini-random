import math
import numpy as np

def dahlquist_rhs(t, y, lam=-50.0):
    return np.array([lam * y[0]], dtype=float)

def dahlquist_jac(t, y, lam=-50.0):
    return np.array([[lam]], dtype=float)

def dahlquist_exact(t, y0=1.0, lam=-50.0):
    return np.array([y0 * math.exp(lam * t)], dtype=float)

def vanderpol_rhs(t, y, mu=100.0):
    return np.array([y[1], mu * (1.0 - y[0] * y[0]) * y[1] - y[0]], dtype=float)

def vanderpol_jac(t, y, mu=100.0):
    return np.array([
        [0.0, 1.0],
        [-2.0 * mu * y[0] * y[1] - 1.0, mu * (1.0 - y[0] * y[0])]
    ], dtype=float)

def robertson_rhs(t, y):
    y1, y2, y3 = y[0], y[1], y[2]
    return np.array([
        -0.04 * y1 + 1e4 * y2 * y3,
        0.04 * y1 - 1e4 * y2 * y3 - 3e7 * y2 * y2,
        3e7 * y2 * y2,
    ], dtype=float)

def robertson_jac(t, y):
    y1, y2, y3 = y[0], y[1], y[2]
    return np.array([
        [-0.04, 1e4 * y3, 1e4 * y2],
        [0.04, -1e4 * y3 - 6e7 * y2, -1e4 * y2],
        [0.0, 6e7 * y2, 0.0],
    ], dtype=float)

def solve_rk4(rhs, y0, t_span, h):
    t0, t1 = t_span
    n_steps = max(1, int(round((t1 - t0) / h)))
    h = (t1 - t0) / n_steps
    t = t0
    y = np.array(y0, dtype=float)
    f_evals = 0
    for _ in range(n_steps):
        k1 = rhs(t, y)
        k2 = rhs(t + 0.5 * h, y + 0.5 * h * k1)
        k3 = rhs(t + 0.5 * h, y + 0.5 * h * k2)
        k4 = rhs(t + h, y + h * k3)
        y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        f_evals += 4
        t += h
        if not np.all(np.isfinite(y)) or np.max(np.abs(y)) > 1e12:
            return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": 0, "diverged": True}
    return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": 0, "diverged": False}

def _newton_solve(res_fn, jac_fn, y_init, tol=1e-10, max_iter=30):
    y = y_init.copy()
    f_evals = 0
    j_evals = 0
    for _ in range(max_iter):
        r = res_fn(y)
        f_evals += 1
        if np.linalg.norm(r, ord=np.inf) < tol:
            return y, f_evals, j_evals, True
        J = jac_fn(y)
        j_evals += 1
        try:
            delta = np.linalg.solve(J, -r)
        except np.linalg.LinAlgError:
            return y, f_evals, j_evals, False
        y = y + delta
        if not np.all(np.isfinite(y)) or np.max(np.abs(y)) > 1e12:
            return y, f_evals, j_evals, False
        if np.linalg.norm(delta, ord=np.inf) < tol * (1.0 + np.linalg.norm(y, ord=np.inf)):
            return y, f_evals, j_evals, True
    return y, f_evals, j_evals, False

def solve_implicit_euler(rhs, jac, y0, t_span, h):
    t0, t1 = t_span
    n_steps = max(1, int(round((t1 - t0) / h)))
    h = (t1 - t0) / n_steps
    t = t0
    y = np.array(y0, dtype=float)
    I = np.eye(len(y))
    f_evals = 0
    j_evals = 0
    for _ in range(n_steps):
        t_next = t + h
        y_prev = y.copy()
        res_fn = lambda z: z - y_prev - h * rhs(t_next, z)
        jac_fn = lambda z: I - h * jac(t_next, z)
        y, fe, je, ok = _newton_solve(res_fn, jac_fn, y_prev)
        f_evals += fe
        j_evals += je
        t = t_next
        if not ok:
            return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": True}
    return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": False}

def solve_trbdf2(rhs, jac, y0, t_span, h):
    # Bank et al. (1985) L-stable 2-stage TR-BDF2 with gamma = 2 - sqrt(2)
    gamma = 2.0 - math.sqrt(2.0)
    d = gamma / 2.0
    w = math.sqrt(2.0) / 4.0
    t0, t1 = t_span
    n_steps = max(1, int(round((t1 - t0) / h)))
    h = (t1 - t0) / n_steps
    t = t0
    y = np.array(y0, dtype=float)
    I = np.eye(len(y))
    f_evals = 0
    j_evals = 0
    for _ in range(n_steps):
        fn = rhs(t, y)
        f_evals += 1
        t_mid = t + gamma * h
        # Stage 1: Trapezoidal rule to t + gamma*h
        rhs1 = y + d * h * fn
        y_mid, fe1, je1, ok1 = _newton_solve(
            lambda z: z - rhs1 - d * h * rhs(t_mid, z),
            lambda z: I - d * h * jac(t_mid, z),
            y + gamma * h * fn if np.max(np.abs(fn)) < 1e4 else y,
        )
        f_evals += fe1
        j_evals += je1
        if not ok1:
            return y_mid, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": True}
        # Stage 2: BDF2 to t + h
        t_next = t + h
        a_mid = 1.0 / (gamma * (2.0 - gamma))
        a_prev = -((1.0 - gamma) ** 2) / (gamma * (2.0 - gamma))
        b_next = (1.0 - gamma) / (2.0 - gamma)
        rhs2 = a_mid * y_mid + a_prev * y
        y_next, fe2, je2, ok2 = _newton_solve(
            lambda z: z - rhs2 - b_next * h * rhs(t_next, z),
            lambda z: I - b_next * h * jac(t_next, z),
            y_mid,
        )
        f_evals += fe2
        j_evals += je2
        if not ok2:
            return y_next, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": True}
        y = y_next
        t = t_next
    return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": False}

def solve_rosenbrock2(rhs, jac, y0, t_span, h):
    # L-stable 2-stage Rosenbrock (ROS2, Verwer et al. 1999) — linearly implicit, 1 Jacobian per step
    gamma = 1.0 - 1.0 / math.sqrt(2.0)
    t0, t1 = t_span
    n_steps = max(1, int(round((t1 - t0) / h)))
    h = (t1 - t0) / n_steps
    t = t0
    y = np.array(y0, dtype=float)
    I = np.eye(len(y))
    f_evals = 0
    j_evals = 0
    for _ in range(n_steps):
        J = jac(t, y)
        j_evals += 1
        W = I - gamma * h * J
        f0 = rhs(t, y)
        f_evals += 1
        try:
            k1 = np.linalg.solve(W, f0)
            f1 = rhs(t + h, y + h * k1)
            f_evals += 1
            k2 = np.linalg.solve(W, f1 - 2.0 * k1)
        except np.linalg.LinAlgError:
            return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": True}
        y = y + 1.5 * h * k1 + 0.5 * h * k2
        t += h
        if not np.all(np.isfinite(y)) or np.max(np.abs(y)) > 1e12:
            return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": True}
    return y, {"steps": n_steps, "f_evals": f_evals, "j_evals": j_evals, "diverged": False}
