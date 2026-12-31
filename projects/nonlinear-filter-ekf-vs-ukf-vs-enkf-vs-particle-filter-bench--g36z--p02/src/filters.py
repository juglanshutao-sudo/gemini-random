import numpy as np

DT = 0.25

def f_step(x: np.ndarray, dt: float = DT) -> np.ndarray:
    px, py, vx, vy = x[0], x[1], x[2], x[3]
    omega = 0.08 * np.sin(0.05 * px)
    c, s = np.cos(omega * dt), np.sin(omega * dt)
    nvx = c * vx - s * vy
    nvy = s * vx + c * vy
    return np.array([px + vx * dt, py + vy * dt, nvx, nvy], dtype=np.float64)

def f_step_batch(X: np.ndarray, dt: float = DT) -> np.ndarray:
    px, py, vx, vy = X[:, 0], X[:, 1], X[:, 2], X[:, 3]
    omega = 0.08 * np.sin(0.05 * px)
    c, s = np.cos(omega * dt), np.sin(omega * dt)
    return np.column_stack([px + vx * dt, py + vy * dt, c * vx - s * vy, s * vx + c * vy])

def F_jacobian(x: np.ndarray, dt: float = DT) -> np.ndarray:
    eps = 1e-6
    J = np.zeros((4, 4), dtype=np.float64)
    for i in range(4):
        xp = x.copy(); xp[i] += eps
        xm = x.copy(); xm[i] -= eps
        J[:, i] = (f_step(xp, dt) - f_step(xm, dt)) / (2.0 * eps)
    return J

def h_obs(x: np.ndarray) -> np.ndarray:
    px, py = x[0], x[1]
    return np.array([np.hypot(px, py), np.arctan2(py, px)], dtype=np.float64)

def h_obs_batch(X: np.ndarray) -> np.ndarray:
    return np.column_stack([np.hypot(X[:, 0], X[:, 1]), np.arctan2(X[:, 1], X[:, 0])])

def H_jacobian(x: np.ndarray) -> np.ndarray:
    px, py = x[0], x[1]
    r2 = max(px * px + py * py, 1e-8)
    r = np.sqrt(r2)
    return np.array([[px / r, py / r, 0.0, 0.0], [-py / r2, px / r2, 0.0, 0.0]], dtype=np.float64)

def wrap_angle(a):
    return (a + np.pi) % (2.0 * np.pi) - np.pi

def simulate_trajectory(steps: int, q_std: float, r_range: float, r_bear: float, rng: np.random.Generator):
    Q = np.diag([q_std**2 * 0.25, q_std**2 * 0.25, q_std**2, q_std**2])
    R = np.diag([r_range**2, r_bear**2])
    x = np.array([12.0, -5.0, 1.4, 0.9], dtype=np.float64)
    xs = np.zeros((steps, 4)); ys = np.zeros((steps, 2))
    for k in range(steps):
        x = f_step(x) + rng.multivariate_normal(np.zeros(4), Q)
        y = h_obs(x) + rng.multivariate_normal(np.zeros(2), R)
        y[1] = float(wrap_angle(y[1]))
        xs[k] = x; ys[k] = y
    return xs, ys, Q, R

def run_ekf(ys: np.ndarray, Q: np.ndarray, R: np.ndarray, x0: np.ndarray, P0: np.ndarray, rng=None):
    x = x0.copy(); P = P0.copy()
    est = np.zeros((len(ys), 4)); covs = np.zeros((len(ys), 4, 4))
    I = np.eye(4)
    for k, y in enumerate(ys):
        F = F_jacobian(x)
        x = f_step(x)
        P = F @ P @ F.T + Q
        H = H_jacobian(x)
        innov = y - h_obs(x); innov[1] = float(wrap_angle(innov[1]))
        S = H @ P @ H.T + R
        K = np.linalg.solve(S, H @ P).T
        x = x + K @ innov
        P = (I - K @ H) @ P @ (I - K @ H).T + K @ R @ K.T
        est[k] = x; covs[k] = P
    return est, covs

def run_ukf(ys: np.ndarray, Q: np.ndarray, R: np.ndarray, x0: np.ndarray, P0: np.ndarray, rng=None):
    """UKF with alpha=1.0, kappa=1.0 so all sigma-point weights are strictly positive (PSD guaranteed)."""
    n = 4; alpha = 1.0; beta = 2.0; kappa = 1.0
    lam = alpha**2 * (n + kappa) - n
    wm = np.full(2 * n + 1, 0.5 / (n + lam))
    wc = wm.copy()
    wm[0] = lam / (n + lam)
    wc[0] = wm[0] + (1.0 - alpha**2 + beta)
    x = x0.copy(); P = P0.copy()
    est = np.zeros((len(ys), 4)); covs = np.zeros((len(ys), 4, 4))
    for k, y in enumerate(ys):
        P_sym = 0.5 * (P + P.T) + 1e-9 * np.eye(n)
        L = np.linalg.cholesky((n + lam) * P_sym)
        sig = np.vstack([x, x + L.T, x - L.T])
        sig_f = f_step_batch(sig)
        x = wm @ sig_f
        dx = sig_f - x
        P = Q + (dx.T * wc) @ dx
        sig_y = h_obs_batch(sig_f)
        y_pred = np.array([wm @ sig_y[:, 0], np.arctan2(wm @ np.sin(sig_y[:, 1]), wm @ np.cos(sig_y[:, 1]))])
        dy = sig_y - y_pred
        dy[:, 1] = wrap_angle(dy[:, 1])
        S = R + (dy.T * wc) @ dy
        S = 0.5 * (S + S.T) + 1e-9 * np.eye(2)
        Pxy = (dx.T * wc) @ dy
        K = np.linalg.solve(S, Pxy.T).T
        innov = y - y_pred; innov[1] = float(wrap_angle(innov[1]))
        x = x + K @ innov
        P = P - K @ S @ K.T
        P = 0.5 * (P + P.T) + 1e-9 * np.eye(n)
        est[k] = x; covs[k] = P
    return est, covs

def run_enkf(ys: np.ndarray, Q: np.ndarray, R: np.ndarray, x0: np.ndarray, P0: np.ndarray, rng: np.random.Generator, m: int = 80):
    if m < 2:
        raise ValueError("Ensemble size m must be >= 2")
    ens = rng.multivariate_normal(x0, P0, size=m)
    est = np.zeros((len(ys), 4)); covs = np.zeros((len(ys), 4, 4))
    for k, y in enumerate(ys):
        ens = f_step_batch(ens) + rng.multivariate_normal(np.zeros(4), Q, size=m)
        y_ens = h_obs_batch(ens)
        xm = ens.mean(axis=0)
        ym = np.array([y_ens[:, 0].mean(), np.arctan2(np.sin(y_ens[:, 1]).mean(), np.cos(y_ens[:, 1]).mean())])
        dx = ens - xm
        dy = y_ens - ym; dy[:, 1] = wrap_angle(dy[:, 1])
        Pxy = (dx.T @ dy) / (m - 1)
        Pyy = (dy.T @ dy) / (m - 1) + R
        K = np.linalg.solve(Pyy, Pxy.T).T
        pert = rng.multivariate_normal(np.zeros(2), R, size=m)
        innov = (y + pert) - y_ens
        innov[:, 1] = wrap_angle(innov[:, 1])
        ens = ens + innov @ K.T
        est[k] = ens.mean(axis=0)
        covs[k] = np.cov(ens.T) + 1e-9 * np.eye(4)
    return est, covs

def run_pf(ys: np.ndarray, Q: np.ndarray, R: np.ndarray, x0: np.ndarray, P0: np.ndarray, rng: np.random.Generator, n_part: int = 400):
    if n_part < 2:
        raise ValueError("Particle count n_part must be >= 2")
    parts = rng.multivariate_normal(x0, P0, size=n_part)
    w = np.full(n_part, 1.0 / n_part)
    invR = np.linalg.inv(R)
    est = np.zeros((len(ys), 4)); covs = np.zeros((len(ys), 4, 4))
    for k, y in enumerate(ys):
        parts = f_step_batch(parts) + rng.multivariate_normal(np.zeros(4), Q, size=n_part)
        y_pred = h_obs_batch(parts)
        diff = y - y_pred
        diff[:, 1] = wrap_angle(diff[:, 1])
        # Accumulate prior log weights properly across non-resampling steps
        logw = np.log(np.maximum(w, 1e-300)) - 0.5 * np.einsum("ij,jk,ik->i", diff, invR, diff)
        logw -= np.max(logw)
        w = np.exp(logw)
        w_sum = float(np.sum(w))
        w = w / w_sum if w_sum > 0 else np.full(n_part, 1.0 / n_part)
        xm = w @ parts
        dx = parts - xm
        P = (dx.T * w) @ dx + 1e-9 * np.eye(4)
        est[k] = xm; covs[k] = P
        ess = 1.0 / float(np.sum(w * w))
        if ess < 0.5 * n_part:
            cdf = np.cumsum(w)
            u0 = rng.uniform(0.0, 1.0 / n_part)
            u = u0 + np.arange(n_part) / n_part
            idx = np.clip(np.searchsorted(cdf, u), 0, n_part - 1)
            parts = parts[idx]
            w.fill(1.0 / n_part)
    return est, covs

FILTERS = {
    "EKF": run_ekf,
    "UKF": run_ukf,
    "EnKF (M=80)": run_enkf,
    "SIR Particle (N=400)": run_pf,
}
