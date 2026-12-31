import math
import numpy as np


def _validate_filter_params(r_range, r_bearing, q_std, n_particles=None, n_ens=None):
    for name, val in (("r_range", r_range), ("r_bearing", r_bearing)):
        if isinstance(val, bool) or not math.isfinite(val) or val <= 0.0:
            raise ValueError(f"{name} must be finite and > 0")
    if isinstance(q_std, bool) or not math.isfinite(q_std) or q_std < 0.0:
        raise ValueError("q_std must be finite and >= 0")
    if n_particles is not None:
        if isinstance(n_particles, bool) or not isinstance(n_particles, int) or n_particles < 1:
            raise ValueError("n_particles must be an integer >= 1")
    if n_ens is not None:
        if isinstance(n_ens, bool) or not isinstance(n_ens, int) or n_ens < 2:
            raise ValueError("n_ens must be an integer >= 2")


def wrap_angle(a):
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def _transition_matrix(dt, w):
    sw, cw = math.sin(w * dt), math.cos(w * dt)
    if abs(w) < 1e-9:
        return np.array([
            [1.0, 0.0, dt, 0.0],
            [0.0, 1.0, 0.0, dt],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=np.float64)
    return np.array([
        [1.0, 0.0, sw / w, -(1.0 - cw) / w],
        [0.0, 1.0, (1.0 - cw) / w, sw / w],
        [0.0, 0.0, cw, -sw],
        [0.0, 0.0, sw, cw],
    ], dtype=np.float64)


def _process_cov(dt, q_std):
    q = q_std * q_std
    return q * np.array([
        [dt**4 / 4.0, 0.0, dt**3 / 2.0, 0.0],
        [0.0, dt**4 / 4.0, 0.0, dt**3 / 2.0],
        [dt**3 / 2.0, 0.0, dt**2, 0.0],
        [0.0, dt**3 / 2.0, 0.0, dt**2],
    ], dtype=np.float64)


def _default_p0():
    # Unified initial uncertainty matching benchmark x0 perturbation std [0.8, 0.8, 0.3, 0.3]
    std0 = np.array([0.8, 0.8, 0.3, 0.3], dtype=np.float64)
    return np.diag(std0 ** 2), std0


def _ensure_psd(M, eps=1e-9):
    M = 0.5 * (M + M.T)
    vals, vecs = np.linalg.eigh(M)
    vals = np.maximum(vals, eps)
    return (vecs * vals) @ vecs.T


def simulate_trajectory(steps=120, dt=0.1, w=0.18, q_std=0.05, r_range=0.25, r_bearing=0.06, seed=0):
    _validate_filter_params(r_range, r_bearing, q_std)
    rng = np.random.default_rng(seed)
    F = _transition_matrix(dt, w)
    Q = _process_cov(dt, q_std)
    L_q = np.linalg.cholesky(Q + 1e-12 * np.eye(4))
    xs = np.zeros((steps, 4), dtype=np.float64)
    zs = np.zeros((steps, 2), dtype=np.float64)
    x = np.array([8.0, 4.0, 1.8, 0.6], dtype=np.float64)
    for t in range(steps):
        x = F @ x + L_q @ rng.standard_normal(4)
        xs[t] = x
        rng_m = math.hypot(x[0], x[1]) + rng.normal(0.0, r_range)
        brg_m = wrap_angle(math.atan2(x[1], x[0]) + rng.normal(0.0, r_bearing))
        zs[t] = [rng_m, brg_m]
    return xs, zs


def run_ekf(zs, x0, dt=0.1, w=0.18, q_std=0.05, r_range=0.25, r_bearing=0.06):
    _validate_filter_params(r_range, r_bearing, q_std)
    F = _transition_matrix(dt, w)
    Q = _process_cov(dt, q_std)
    R = np.diag([r_range * r_range, r_bearing * r_bearing])
    x = np.asarray(x0, dtype=np.float64).copy()
    P, _ = _default_p0()
    est = np.zeros((len(zs), 4), dtype=np.float64)
    I4 = np.eye(4)
    for t, z in enumerate(zs):
        x = F @ x
        P = F @ P @ F.T + Q
        px, py = x[0], x[1]
        r2 = max(px * px + py * py, 1e-6)
        r = math.sqrt(r2)
        h = np.array([r, math.atan2(py, px)])
        H = np.array([[px / r, py / r, 0.0, 0.0], [-py / r2, px / r2, 0.0, 0.0]])
        y = np.array([z[0] - h[0], wrap_angle(z[1] - h[1])])
        S = _ensure_psd(H @ P @ H.T + R)
        K = np.linalg.solve(S.T, (P @ H.T).T).T
        x = x + K @ y
        I_KH = I4 - K @ H
        P = _ensure_psd(I_KH @ P @ I_KH.T + K @ R @ K.T)
        est[t] = x
    return est


def run_ukf(zs, x0, dt=0.1, w=0.18, q_std=0.05, r_range=0.25, r_bearing=0.06):
    _validate_filter_params(r_range, r_bearing, q_std)
    F = _transition_matrix(dt, w)
    Q = _process_cov(dt, q_std)
    R = np.diag([r_range * r_range, r_bearing * r_bearing])
    n = 4
    # Positive-weight parameterization (alpha=1.0, kappa=1.0 => lam=1.0, Wm[0]=0.2 > 0, Wc[0]=0.2 > 0)
    alpha, beta, kappa = 1.0, 2.0, 1.0
    lam = alpha * alpha * (n + kappa) - n
    Wm = np.full(2 * n + 1, 0.5 / (n + lam))
    Wc = Wm.copy()
    Wm[0] = lam / (n + lam)
    Wc[0] = Wm[0] + (1.0 - alpha * alpha + beta)
    x = np.asarray(x0, dtype=np.float64).copy()
    P, _ = _default_p0()
    est = np.zeros((len(zs), 4), dtype=np.float64)
    for t, z in enumerate(zs):
        P_reg = _ensure_psd((n + lam) * P)
        L = np.linalg.cholesky(P_reg)
        sig = np.zeros((2 * n + 1, n))
        sig[0] = x
        for i in range(n):
            sig[i + 1] = x + L[:, i]
            sig[n + i + 1] = x - L[:, i]
        sig_p = sig @ F.T
        x_p = Wm @ sig_p
        dx = sig_p - x_p
        P_p = _ensure_psd((dx.T * Wc) @ dx + Q)
        rng_s = np.hypot(sig_p[:, 0], sig_p[:, 1])
        brg_s = np.arctan2(sig_p[:, 1], sig_p[:, 0])
        z_rng = float(Wm @ rng_s)
        z_brg = math.atan2(float(Wm @ np.sin(brg_s)), float(Wm @ np.cos(brg_s)))
        dz = np.column_stack([rng_s - z_rng, wrap_angle(brg_s - z_brg)])
        S = _ensure_psd((dz.T * Wc) @ dz + R)
        Pxz = (dx.T * Wc) @ dz
        K = np.linalg.solve(S.T, Pxz.T).T
        y = np.array([z[0] - z_rng, wrap_angle(z[1] - z_brg)])
        x = x_p + K @ y
        P = _ensure_psd(P_p - K @ S @ K.T)
        est[t] = x
    return est


def run_particle_filter(zs, x0, dt=0.1, w=0.18, q_std=0.05, r_range=0.25, r_bearing=0.06, n_particles=250, seed=0, return_diagnostics=False):
    _validate_filter_params(r_range, r_bearing, q_std, n_particles=n_particles)
    rng = np.random.default_rng(seed + 1000)
    F = _transition_matrix(dt, w)
    Q = _process_cov(dt, q_std)
    L_q = np.linalg.cholesky(Q + 1e-12 * np.eye(4))
    _, std0 = _default_p0()
    parts = np.asarray(x0, dtype=np.float64)[None, :] + rng.normal(0.0, std0, size=(n_particles, 4))
    weights = np.full(n_particles, 1.0 / n_particles)
    est = np.zeros((len(zs), 4), dtype=np.float64)
    ess_fracs = []
    inv_rr = 1.0 / (2.0 * r_range * r_range)
    inv_rb = 1.0 / (2.0 * r_bearing * r_bearing)
    for t, z in enumerate(zs):
        parts = parts @ F.T + rng.standard_normal((n_particles, 4)) @ L_q.T
        rng_p = np.hypot(parts[:, 0], parts[:, 1])
        brg_p = np.arctan2(parts[:, 1], parts[:, 0])
        dr = z[0] - rng_p
        db = wrap_angle(z[1] - brg_p)
        log_w = np.log(weights + 1e-300) - dr * dr * inv_rr - db * db * inv_rb
        log_w -= np.max(log_w)
        w_un = np.exp(log_w)
        weights = w_un / np.sum(w_un)
        est[t] = weights @ parts
        ess = 1.0 / float(np.sum(weights * weights))
        ess_fracs.append(ess / n_particles)
        if ess < 0.5 * n_particles:
            positions = (rng.random() + np.arange(n_particles)) / n_particles
            csum = np.cumsum(weights)
            csum[-1] = 1.0
            idx = np.searchsorted(csum, positions)
            parts = parts[idx]
            weights.fill(1.0 / n_particles)
    if return_diagnostics:
        return est, {"mean_ess_frac": float(np.mean(ess_fracs)), "min_ess_frac": float(np.min(ess_fracs))}
    return est


def run_enkf(zs, x0, dt=0.1, w=0.18, q_std=0.05, r_range=0.25, r_bearing=0.06, n_ens=80, seed=0):
    _validate_filter_params(r_range, r_bearing, q_std, n_ens=n_ens)
    rng = np.random.default_rng(seed + 2000)
    F = _transition_matrix(dt, w)
    Q = _process_cov(dt, q_std)
    L_q = np.linalg.cholesky(Q + 1e-12 * np.eye(4))
    R = np.diag([r_range * r_range, r_bearing * r_bearing])
    _, std0 = _default_p0()
    X = np.asarray(x0, dtype=np.float64)[None, :] + rng.normal(0.0, std0, size=(n_ens, 4))
    est = np.zeros((len(zs), 4), dtype=np.float64)
    for t, z in enumerate(zs):
        X = X @ F.T + rng.standard_normal((n_ens, 4)) @ L_q.T
        rng_e = np.hypot(X[:, 0], X[:, 1])
        brg_e = np.arctan2(X[:, 1], X[:, 0])
        xm = np.mean(X, axis=0)
        z_rng = float(np.mean(rng_e))
        z_brg = math.atan2(float(np.mean(np.sin(brg_e))), float(np.mean(np.cos(brg_e))))
        Ax = X - xm
        Az = np.column_stack([rng_e - z_rng, wrap_angle(brg_e - z_brg)])
        Pxz = (Ax.T @ Az) / (n_ens - 1)
        Pzz = _ensure_psd((Az.T @ Az) / (n_ens - 1) + R)
        K = np.linalg.solve(Pzz.T, Pxz.T).T
        z_pert = np.column_stack([
            z[0] + rng.normal(0.0, r_range, size=n_ens),
            wrap_angle(z[1] + rng.normal(0.0, r_bearing, size=n_ens)),
        ])
        innov = np.column_stack([z_pert[:, 0] - rng_e, wrap_angle(z_pert[:, 1] - brg_e)])
        X = X + innov @ K.T
        est[t] = np.mean(X, axis=0)
    return est


def position_rmse(truth, est):
    diff = truth[:, :2] - est[:, :2]
    return float(np.sqrt(np.mean(np.sum(diff * diff, axis=1))))


def velocity_rmse(truth, est):
    diff = truth[:, 2:] - est[:, 2:]
    return float(np.sqrt(np.mean(np.sum(diff * diff, axis=1))))

pos_rmse = position_rmse
