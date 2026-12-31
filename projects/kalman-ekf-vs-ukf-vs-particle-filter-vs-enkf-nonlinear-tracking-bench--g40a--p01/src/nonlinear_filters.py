"""Nonlinear 2D Range-Bearing Tracking Filters: EKF, UKF, Bootstrap Particle Filter, EnKF."""
from __future__ import annotations
import math
import numpy as np


def wrap_angle(a: float | np.ndarray) -> float | np.ndarray:
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def simulate_trajectory(
    T: int = 60,
    dt: float = 0.25,
    turn_rate: float = 0.22,
    q_std: float = 0.08,
    r_range: float = 0.25,
    r_bearing: float = 0.04,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray]:
    """Simulate 2D coordinated-turn target [px, py, vx, vy] with range-bearing radar at origin."""
    rng = np.random.default_rng(int(seed))
    x = np.array([10.0, 2.0, -1.2, 2.2], dtype=np.float64)
    xs = np.empty((T, 4), dtype=np.float64)
    zs = np.empty((T, 2), dtype=np.float64)
    w = turn_rate
    cw, sw = math.cos(w * dt), math.sin(w * dt)
    F = np.array([
        [1.0, 0.0, sw / w if abs(w) > 1e-6 else dt, -(1.0 - cw) / w if abs(w) > 1e-6 else 0.0],
        [0.0, 1.0, (1.0 - cw) / w if abs(w) > 1e-6 else 0.0, sw / w if abs(w) > 1e-6 else dt],
        [0.0, 0.0, cw, -sw],
        [0.0, 0.0, sw, cw],
    ], dtype=np.float64)
    for t in range(T):
        x = F @ x + rng.normal(0.0, q_std, size=4) * np.array([dt * 0.5, dt * 0.5, 1.0, 1.0])
        xs[t] = x
        rng_m = math.hypot(x[0], x[1]) + rng.normal(0.0, r_range)
        brg_m = wrap_angle(math.atan2(x[1], x[0]) + rng.normal(0.0, r_bearing))
        zs[t] = (max(0.1, rng_m), brg_m)
    return xs, zs


def _f_matrix(dt: float, w: float) -> np.ndarray:
    cw, sw = math.cos(w * dt), math.sin(w * dt)
    return np.array([
        [1.0, 0.0, sw / w if abs(w) > 1e-6 else dt, -(1.0 - cw) / w if abs(w) > 1e-6 else 0.0],
        [0.0, 1.0, (1.0 - cw) / w if abs(w) > 1e-6 else 0.0, sw / w if abs(w) > 1e-6 else dt],
        [0.0, 0.0, cw, -sw],
        [0.0, 0.0, sw, cw],
    ], dtype=np.float64)


def _h_obs(x: np.ndarray) -> np.ndarray:
    return np.array([math.hypot(x[0], x[1]), math.atan2(x[1], x[0])], dtype=np.float64)


def run_ekf(zs: np.ndarray, x0: np.ndarray, dt: float = 0.25, w: float = 0.22, q_std: float = 0.08, r_range: float = 0.25, r_bearing: float = 0.04) -> np.ndarray:
    F = _f_matrix(dt, w)
    Q = np.diag([(dt * 0.5 * q_std) ** 2, (dt * 0.5 * q_std) ** 2, q_std ** 2, q_std ** 2])
    R = np.diag([r_range ** 2, r_bearing ** 2])
    x = x0.astype(np.float64).copy()
    P = np.diag([1.0, 1.0, 0.5, 0.5])
    est = np.empty((len(zs), 4), dtype=np.float64)
    I4 = np.eye(4)
    for t, z in enumerate(zs):
        x = F @ x
        P = F @ P @ F.T + Q
        px, py = x[0], x[1]
        r2 = max(px * px + py * py, 1e-6)
        r = math.sqrt(r2)
        H = np.array([[px / r, py / r, 0.0, 0.0], [-py / r2, px / r2, 0.0, 0.0]], dtype=np.float64)
        y = z - np.array([r, math.atan2(py, px)])
        y[1] = wrap_angle(y[1])
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        x = x + K @ y
        P = (I4 - K @ H) @ P @ (I4 - K @ H).T + K @ R @ K.T
        est[t] = x
    return est


def run_ukf(zs: np.ndarray, x0: np.ndarray, dt: float = 0.25, w: float = 0.22, q_std: float = 0.08, r_range: float = 0.25, r_bearing: float = 0.04) -> np.ndarray:
    n = 4
    alpha, beta, kappa = 0.3, 2.0, 0.0
    lam = alpha * alpha * (n + kappa) - n
    Wm = np.full(2 * n + 1, 0.5 / (n + lam))
    Wc = Wm.copy()
    Wm[0] = lam / (n + lam)
    Wc[0] = Wm[0] + (1.0 - alpha * alpha + beta)
    F = _f_matrix(dt, w)
    Q = np.diag([(dt * 0.5 * q_std) ** 2, (dt * 0.5 * q_std) ** 2, q_std ** 2, q_std ** 2])
    R = np.diag([r_range ** 2, r_bearing ** 2])
    x = x0.astype(np.float64).copy()
    P = np.diag([1.0, 1.0, 0.5, 0.5])
    est = np.empty((len(zs), 4), dtype=np.float64)
    for t, z in enumerate(zs):
        P = 0.5 * (P + P.T) + 1e-9 * np.eye(n)
        L = np.linalg.cholesky((n + lam) * P)
        sig = np.empty((2 * n + 1, n))
        sig[0] = x
        for i in range(n):
            sig[1 + i] = x + L[:, i]
            sig[1 + n + i] = x - L[:, i]
        sig_p = sig @ F.T
        x_p = Wm @ sig_p
        dx = sig_p - x_p
        P_p = (dx.T * Wc) @ dx + Q
        Z_sig = np.column_stack([np.hypot(sig_p[:, 0], sig_p[:, 1]), np.arctan2(sig_p[:, 1], sig_p[:, 0])])
        # Circular mean for bearing
        z_r = float(Wm @ Z_sig[:, 0])
        z_b = math.atan2(float(Wm @ np.sin(Z_sig[:, 1])), float(Wm @ np.cos(Z_sig[:, 1])))
        z_p = np.array([z_r, z_b])
        dz = Z_sig - z_p
        dz[:, 1] = wrap_angle(dz[:, 1])
        S = (dz.T * Wc) @ dz + R
        Cxz = (dx.T * Wc) @ dz
        K = Cxz @ np.linalg.inv(S)
        innov = z - z_p
        innov[1] = wrap_angle(innov[1])
        x = x_p + K @ innov
        P = P_p - K @ S @ K.T
        est[t] = x
    return est


def run_particle_filter(zs: np.ndarray, x0: np.ndarray, n_particles: int = 250, dt: float = 0.25, w: float = 0.22, q_std: float = 0.08, r_range: float = 0.25, r_bearing: float = 0.04, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(int(seed))
    F = _f_matrix(dt, w)
    q_vec = np.array([dt * 0.5 * q_std, dt * 0.5 * q_std, q_std, q_std])
    particles = x0[None, :] + rng.normal(0.0, [1.0, 1.0, 0.5, 0.5], size=(n_particles, 4))
    weights = np.full(n_particles, 1.0 / n_particles)
    est = np.empty((len(zs), 4), dtype=np.float64)
    inv_2rr = 0.5 / (r_range ** 2)
    inv_2rb = 0.5 / (r_bearing ** 2)
    for t, z in enumerate(zs):
        particles = particles @ F.T + rng.normal(0.0, q_vec, size=(n_particles, 4))
        pr = np.hypot(particles[:, 0], particles[:, 1])
        pb = np.arctan2(particles[:, 1], particles[:, 0])
        dr = z[0] - pr
        db = wrap_angle(z[1] - pb)
        log_w = -inv_2rr * (dr * dr) - inv_2rb * (db * db)
        log_w -= np.max(log_w)
        w_un = np.exp(log_w)
        weights = w_un / np.maximum(np.sum(w_un), 1e-300)
        est[t] = weights @ particles
        # Systematic resampling when ESS < N/2
        ess = 1.0 / float(np.sum(weights * weights))
        if ess < 0.5 * n_particles:
            cdf = np.cumsum(weights)
            cdf[-1] = 1.0
            u0 = rng.random() / n_particles
            u = u0 + np.arange(n_particles) / n_particles
            idx = np.searchsorted(cdf, u)
            particles = particles[idx]
            weights.fill(1.0 / n_particles)
    return est


def run_enkf(zs: np.ndarray, x0: np.ndarray, n_ens: int = 80, dt: float = 0.25, w: float = 0.22, q_std: float = 0.08, r_range: float = 0.25, r_bearing: float = 0.04, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(int(seed))
    F = _f_matrix(dt, w)
    q_vec = np.array([dt * 0.5 * q_std, dt * 0.5 * q_std, q_std, q_std])
    R = np.diag([r_range ** 2, r_bearing ** 2])
    ens = x0[None, :] + rng.normal(0.0, [1.0, 1.0, 0.5, 0.5], size=(n_ens, 4))
    est = np.empty((len(zs), 4), dtype=np.float64)
    for t, z in enumerate(zs):
        ens = ens @ F.T + rng.normal(0.0, q_vec, size=(n_ens, 4))
        Hx = np.column_stack([np.hypot(ens[:, 0], ens[:, 1]), np.arctan2(ens[:, 1], ens[:, 0])])
        xm = ens.mean(axis=0)
        zm = np.array([Hx[:, 0].mean(), math.atan2(np.sin(Hx[:, 1]).mean(), np.cos(Hx[:, 1]).mean())])
        Ax = ens - xm
        Az = Hx - zm
        Az[:, 1] = wrap_angle(Az[:, 1])
        Pxz = (Ax.T @ Az) / (n_ens - 1)
        Pzz = (Az.T @ Az) / (n_ens - 1) + R
        K = Pxz @ np.linalg.inv(Pzz)
        z_pert = z[None, :] + rng.normal(0.0, [r_range, r_bearing], size=(n_ens, 2))
        innov = z_pert - Hx
        innov[:, 1] = wrap_angle(innov[:, 1])
        ens = ens + innov @ K.T
        est[t] = ens.mean(axis=0)
    return est


def pos_rmse(truth: np.ndarray, est: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.sum((truth[:, :2] - est[:, :2]) ** 2, axis=1))))
