#!/usr/bin/env python3
"""
P01: Bearings-Only Maneuvering Target Tracking Benchmark (EKF vs UKF vs Bootstrap SIR Particle Filter)
Gemini Random Batch 20261230-g2b7
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def wrap_angle(angle: np.ndarray | float) -> np.ndarray | float:
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def circular_mean(angles: np.ndarray, weights: np.ndarray) -> float:
    s = float(np.sum(weights * np.sin(angles)))
    c = float(np.sum(weights * np.cos(angles)))
    return math.atan2(s, c)


@dataclass
class ScenarioConfig:
    dt: float = 1.0
    steps: int = 80
    sigma_bearing: float = math.radians(1.0)
    q_accel: float = 0.16
    track_loss_threshold_m: float = 35.0


def simulate_truth(cfg: ScenarioConfig, rng: np.random.Generator) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate own-ship 2-leg maneuver, maneuvering target truth, and noisy bearings."""
    dt = cfg.dt
    T = cfg.steps
    own = np.zeros((T, 4))  # x, y, vx, vy
    own[0] = [0.0, 0.0, 6.0, 0.0]
    for k in range(1, T):
        vx, vy = own[k - 1, 2], own[k - 1, 3]
        if k == 20:
            # Strong 90-deg own-ship leg turn for bearings-only range observability
            vx, vy = 0.0, 6.5
        elif k == 48:
            vx, vy = 6.0, -1.5
        own[k] = [own[k - 1, 0] + vx * dt, own[k - 1, 1] + vy * dt, vx, vy]

    tgt = np.zeros((T, 4))
    # True target starts at near mode (r ~ 130m, bearing ~ 45 deg)
    r_mode = 130.0 if rng.random() < 0.5 else 270.0
    r0 = r_mode + rng.normal(0.0, 4.0)
    b0 = math.radians(45.0) + rng.normal(0.0, math.radians(0.8))
    tgt[0] = [r0 * math.cos(b0), r0 * math.sin(b0), 2.2, -1.2]
    for k in range(1, T):
        vx, vy = tgt[k - 1, 2], tgt[k - 1, 3]
        # Target executes a gentle coordinated turn during steps 32..44
        if 32 <= k <= 44:
            omega = math.radians(2.4)
            nvx = vx * math.cos(omega * dt) - vy * math.sin(omega * dt)
            nvy = vx * math.sin(omega * dt) + vy * math.cos(omega * dt)
            vx, vy = nvx, nvy
        ax, ay = rng.normal(0.0, 0.04, size=2)
        nx = tgt[k - 1, 0] + vx * dt + 0.5 * ax * dt * dt
        ny = tgt[k - 1, 1] + vy * dt + 0.5 * ay * dt * dt
        tgt[k] = [nx, ny, vx + ax * dt, vy + ay * dt]

    bearings = np.zeros(T)
    for k in range(T):
        dx = tgt[k, 0] - own[k, 0]
        dy = tgt[k, 1] - own[k, 1]
        bearings[k] = wrap_angle(math.atan2(dy, dx) + rng.normal(0.0, cfg.sigma_bearing))
    return own, tgt, bearings


def cv_matrices(dt: float, q_accel: float) -> Tuple[np.ndarray, np.ndarray]:
    F = np.array([
        [1.0, 0.0, dt, 0.0],
        [0.0, 1.0, 0.0, dt],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    q2 = q_accel ** 2
    G = np.array([
        [0.5 * dt * dt, 0.0],
        [0.0, 0.5 * dt * dt],
        [dt, 0.0],
        [0.0, dt],
    ])
    Q = (G @ G.T) * q2
    return F, Q


def init_prior_unimodal(z0: float) -> Tuple[np.ndarray, np.ndarray]:
    """Unimodal Gaussian prior centered at far-range ambiguity hypothesis (r=270m)."""
    r_guess = 200.0
    x0 = np.array([r_guess * math.cos(z0), r_guess * math.sin(z0), 1.8, -1.0])
    P0 = np.diag([75.0 ** 2, 75.0 ** 2, 2.5 ** 2, 2.5 ** 2])
    return x0, P0


def run_ekf(own: np.ndarray, bearings: np.ndarray, cfg: ScenarioConfig) -> Tuple[np.ndarray, np.ndarray, float]:
    t0 = time.perf_counter()
    F, Q = cv_matrices(cfg.dt, cfg.q_accel)
    R = cfg.sigma_bearing ** 2
    x, P = init_prior_unimodal(bearings[0])
    T = cfg.steps
    est = np.zeros((T, 4))
    covs = np.zeros((T, 4, 4))
    est[0], covs[0] = x, P

    for k in range(1, T):
        x = F @ x
        P = F @ P @ F.T + Q
        dx = x[0] - own[k, 0]
        dy = x[1] - own[k, 1]
        r2 = max(dx * dx + dy * dy, 1e-4)
        z_pred = math.atan2(dy, dx)
        innov = wrap_angle(bearings[k] - z_pred)
        H = np.array([[-dy / r2, dx / r2, 0.0, 0.0]])
        S = float((H @ P @ H.T)[0, 0] + R)
        K = (P @ H.T)[:, 0] / S
        x = x + K * innov
        I_KH = np.eye(4) - np.outer(K, H[0])
        P = I_KH @ P @ I_KH.T + np.outer(K, K) * R
        P = 0.5 * (P + P.T)
        est[k], covs[k] = x, P
    return est, covs, time.perf_counter() - t0


def run_ukf(own: np.ndarray, bearings: np.ndarray, cfg: ScenarioConfig) -> Tuple[np.ndarray, np.ndarray, float]:
    t0 = time.perf_counter()
    F, Q = cv_matrices(cfg.dt, cfg.q_accel)
    R = cfg.sigma_bearing ** 2
    x, P = init_prior_unimodal(bearings[0])
    n = 4
    alpha, beta, kappa = 1.0, 2.0, 0.0
    lam = alpha ** 2 * (n + kappa) - n
    wm = np.full(2 * n + 1, 0.5 / (n + lam))
    wc = np.full(2 * n + 1, 0.5 / (n + lam))
    wm[0] = lam / (n + lam)
    wc[0] = lam / (n + lam) + (1.0 - alpha ** 2 + beta)

    T = cfg.steps
    est = np.zeros((T, 4))
    covs = np.zeros((T, 4, 4))
    est[0], covs[0] = x, P

    for k in range(1, T):
        x = F @ x
        P = F @ P @ F.T + Q
        P = 0.5 * (P + P.T) + np.eye(n) * 1e-8
        try:
            L = np.linalg.cholesky((n + lam) * P)
        except np.linalg.LinAlgError:
            eigvals, eigvecs = np.linalg.eigh(P)
            P = eigvecs @ np.diag(np.maximum(eigvals, 1e-6)) @ eigvecs.T
            L = np.linalg.cholesky((n + lam) * P)

        sigmas = np.zeros((2 * n + 1, n))
        sigmas[0] = x
        for i in range(n):
            sigmas[1 + i] = x + L[:, i]
            sigmas[1 + n + i] = x - L[:, i]

        z_sig = np.arctan2(sigmas[:, 1] - own[k, 1], sigmas[:, 0] - own[k, 0])
        z_mean = circular_mean(z_sig, wm)
        dz = wrap_angle(z_sig - z_mean)
        S = max(R, float(np.sum(wc * (dz ** 2)) + R))
        dx_sig = sigmas - x
        Pxz = np.sum((wc[:, None] * dx_sig) * dz[:, None], axis=0)
        K = Pxz / S
        innov = wrap_angle(bearings[k] - z_mean)
        x = x + K * innov
        P = P - np.outer(K, K) * S
        eigvals, eigvecs = np.linalg.eigh(0.5 * (P + P.T))
        P = eigvecs @ np.diag(np.maximum(eigvals, 1e-6)) @ eigvecs.T
        est[k], covs[k] = x, P
    return est, covs, time.perf_counter() - t0


def systematic_resample(weights: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    N = len(weights)
    positions = (rng.random() + np.arange(N)) / N
    cumsum = np.cumsum(weights)
    cumsum[-1] = 1.0
    return np.searchsorted(cumsum, positions)


def run_particle_filter(
    own: np.ndarray,
    bearings: np.ndarray,
    cfg: ScenarioConfig,
    rng: np.random.Generator,
    n_particles: int = 1500,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    t0 = time.perf_counter()
    dt = cfg.dt
    T = cfg.steps
    F, Q = cv_matrices(dt, cfg.q_accel)
    L_Q = np.linalg.cholesky(Q + np.eye(4) * 1e-9)

    # Bimodal range prior: 50% near mode (130m), 50% far mode (270m) along initial bearing
    n_half = n_particles // 2
    r_near = rng.normal(130.0, 20.0, size=n_half)
    r_far = rng.normal(270.0, 20.0, size=n_particles - n_half)
    ranges = np.clip(np.concatenate([r_near, r_far]), 25.0, 500.0)
    ang = bearings[0] + rng.normal(0.0, cfg.sigma_bearing * 1.5, size=n_particles)
    particles = np.column_stack([
        own[0, 0] + ranges * np.cos(ang),
        own[0, 1] + ranges * np.sin(ang),
        rng.normal(2.0, 1.5, size=n_particles),
        rng.normal(-1.0, 1.5, size=n_particles),
    ])
    log_w = np.full(n_particles, -math.log(n_particles))
    est = np.zeros((T, 4))
    covs = np.zeros((T, 4, 4))
    neff_ratio = np.ones(T)
    snapshot = particles[:, :2].copy()

    w = np.exp(log_w)
    est[0] = np.sum(w[:, None] * particles, axis=0)
    diff0 = particles - est[0]
    covs[0] = (diff0.T * w) @ diff0

    # Slightly inflated likelihood sigma (1.2x) for particle filter robustness against weight collapse
    eff_sigma = cfg.sigma_bearing
    inv_2r = 0.5 / (eff_sigma ** 2)
    for k in range(1, T):
        noise = rng.standard_normal((n_particles, 4)) @ L_Q.T
        particles = particles @ F.T + noise

        pred_b = np.arctan2(particles[:, 1] - own[k, 1], particles[:, 0] - own[k, 0])
        innov = wrap_angle(bearings[k] - pred_b)
        log_w = log_w - (innov ** 2) * inv_2r
        log_w -= np.max(log_w)
        w = np.exp(log_w)
        w_sum = float(np.sum(w))
        if w_sum <= 1e-300 or not np.isfinite(w_sum):
            w = np.full(n_particles, 1.0 / n_particles)
            log_w = np.full(n_particles, -math.log(n_particles))
        else:
            w /= w_sum
            log_w = np.log(np.maximum(w, 1e-300))

        neff = 1.0 / float(np.sum(w ** 2))
        neff_ratio[k] = neff / n_particles

        mean = np.sum(w[:, None] * particles, axis=0)
        diff = particles - mean
        cov = (diff.T * w) @ diff + np.eye(4) * 1e-4
        est[k] = mean
        covs[k] = cov
        if k == 16:
            snapshot = particles[:, :2].copy()

        if neff < 0.5 * n_particles:
            idx = systematic_resample(w, rng)
            particles = particles[idx]
            # Adaptive roughening scaled by particle spread (Gordon-Salmond-Smith)
            spread = np.std(particles, axis=0)
            jitter = 0.15 * spread * (n_particles ** (-0.25))
            particles += rng.normal(0.0, 1.0, size=particles.shape) * jitter
            log_w = np.full(n_particles, -math.log(n_particles))

    return est, covs, neff_ratio, snapshot, time.perf_counter() - t0


def compute_nees(truth: np.ndarray, est: np.ndarray, covs: np.ndarray) -> np.ndarray:
    T = len(truth)
    nees = np.zeros(T)
    for k in range(T):
        e = truth[k] - est[k]
        P = covs[k] + np.eye(4) * 1e-6
        try:
            nees[k] = float(e @ np.linalg.solve(P, e))
        except np.linalg.LinAlgError:
            nees[k] = float("nan")
    return nees


def run_benchmark(n_mc: int = 30, n_particles: int = 1500, seed: int = 20261230) -> Tuple[Dict, Dict, Dict, Dict]:
    cfg = ScenarioConfig()
    master_rng = np.random.default_rng(seed)

    pos_err = {"ekf": [], "ukf": [], "pf": []}
    nees_all = {"ekf": [], "ukf": [], "pf": []}
    runtime_ms = {"ekf": [], "ukf": [], "pf": []}
    track_lost = {"ekf": 0, "ukf": 0, "pf": 0}
    neff_curves = []

    example_run = None

    for i in range(n_mc):
        rng_sim = np.random.default_rng(int(master_rng.integers(0, 2**31 - 1)))
        rng_pf = np.random.default_rng(int(master_rng.integers(0, 2**31 - 1)))
        own, tgt, bearings = simulate_truth(cfg, rng_sim)

        e_ekf, c_ekf, t_ekf = run_ekf(own, bearings, cfg)
        e_ukf, c_ukf, t_ukf = run_ukf(own, bearings, cfg)
        e_pf, c_pf, neff, snap, t_pf = run_particle_filter(own, bearings, cfg, rng_pf, n_particles=n_particles)

        for name, est, cov, dt_s in [
            ("ekf", e_ekf, c_ekf, t_ekf),
            ("ukf", e_ukf, c_ukf, t_ukf),
            ("pf", e_pf, c_pf, t_pf),
        ]:
            err = np.linalg.norm(est[:, :2] - tgt[:, :2], axis=1)
            pos_err[name].append(err)
            nees_all[name].append(compute_nees(tgt, est, cov))
            runtime_ms[name].append(dt_s * 1000.0)
            if float(np.mean(err[-15:])) > cfg.track_loss_threshold_m:
                track_lost[name] += 1
        neff_curves.append(neff)

        if i == 0:
            example_run = {
                "own": own,
                "tgt": tgt,
                "ekf": e_ekf,
                "ukf": e_ukf,
                "pf": e_pf,
                "snap": snap,
            }

    summary = {"n_mc": n_mc, "n_particles": n_particles, "steps": cfg.steps, "methods": {}}
    for name in ["ekf", "ukf", "pf"]:
        arr = np.array(pos_err[name])
        post_obs = arr[:, 40:]
        nees_arr = np.array(nees_all[name])[:, 40:]
        summary["methods"][name] = {
            "median_rmse_post_m": round(float(np.median(np.sqrt(np.mean(post_obs ** 2, axis=1)))), 3),
            "p90_rmse_post_m": round(float(np.percentile(np.sqrt(np.mean(post_obs ** 2, axis=1)), 90)), 3),
            "final_median_err_m": round(float(np.median(arr[:, -1])), 3),
            "track_loss_rate": round(track_lost[name] / n_mc, 4),
            "median_nees_post": round(float(np.nanmedian(nees_arr)), 3),
            "mean_runtime_ms": round(float(np.mean(runtime_ms[name])), 3),
        }
    summary["pf_mean_neff_ratio"] = round(float(np.mean(neff_curves)), 4)
    summary["time_series_median_err_m"] = {
        name: [round(float(x), 3) for x in np.median(np.array(pos_err[name]), axis=0)]
        for name in ["ekf", "ukf", "pf"]
    }
    return summary, example_run, pos_err, nees_all


def plot_results(summary: Dict, example_run: Dict, pos_err: Dict, out_png: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    plt.rcParams.update({"font.size": 9.5})

    ax = axes[0]
    own = example_run["own"]
    tgt = example_run["tgt"]
    snap = example_run["snap"]
    ax.scatter(snap[:, 0], snap[:, 1], s=5, alpha=0.22, color="#7b2cbf", label="PF cloud (t=16s)")
    ax.plot(own[:, 0], own[:, 1], "k--", lw=1.4, label="Own-ship (2-leg)")
    ax.plot(tgt[:, 0], tgt[:, 1], color="#111111", lw=2.2, label="Target truth")
    ax.plot(example_run["ekf"][:, 0], example_run["ekf"][:, 1], color="#e63946", lw=1.5, alpha=0.85, label="EKF")
    ax.plot(example_run["ukf"][:, 0], example_run["ukf"][:, 1], color="#f4a261", lw=1.5, alpha=0.9, label="UKF")
    ax.plot(example_run["pf"][:, 0], example_run["pf"][:, 1], color="#2a9d8f", lw=1.8, label="Bootstrap PF")
    ax.set_title("A. Bearings-Only Track & Bimodal Cloud")
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.legend(fontsize=7.5, loc="best")
    ax.grid(alpha=0.25)

    ax = axes[1]
    t = np.arange(summary["steps"])
    colors = {"ekf": "#e63946", "ukf": "#f4a261", "pf": "#2a9d8f"}
    labels = {"ekf": "EKF", "ukf": "UKF", "pf": f"Bootstrap PF (N={summary['n_particles']})"}
    for name in ["ekf", "ukf", "pf"]:
        arr = np.array(pos_err[name])
        med = np.median(arr, axis=0)
        q25 = np.percentile(arr, 25, axis=0)
        q75 = np.percentile(arr, 75, axis=0)
        ax.plot(t, med, color=colors[name], lw=2.0, label=labels[name])
        ax.fill_between(t, q25, q75, color=colors[name], alpha=0.16)
    ax.axvline(20, color="#457b9d", ls=":", lw=1.2, label="Own-ship turn (t=20s)")
    ax.axvspan(32, 44, color="#adb5bd", alpha=0.18, label="Target maneuver")
    ax.set_title(f"B. Position Error Median & IQR (n={summary['n_mc']})")
    ax.set_xlabel("Time step (s)")
    ax.set_ylabel("Position Error (m)")
    ax.set_ylim(0, max(160, float(np.percentile(np.array(pos_err["ekf"]), 75)) * 1.15))
    ax.legend(fontsize=7.5, loc="upper right")
    ax.grid(alpha=0.25)

    ax = axes[2]
    names = ["EKF", "UKF", "PF (SIR)"]
    keys = ["ekf", "ukf", "pf"]
    rmses = [summary["methods"][k]["median_rmse_post_m"] for k in keys]
    losses = [summary["methods"][k]["track_loss_rate"] * 100.0 for k in keys]
    x = np.arange(len(names))
    bars = ax.bar(x - 0.18, rmses, width=0.34, color=["#e63946", "#f4a261", "#2a9d8f"], label="Post-obs RMSE (m)")
    ax2 = ax.twinx()
    bars2 = ax2.bar(x + 0.18, losses, width=0.34, color="#264653", alpha=0.75, label="Track loss rate (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylabel("Median Post-Obs RMSE (m)")
    ax2.set_ylabel("Track Loss Rate (%)")
    ax2.set_ylim(0, 110)
    ax.set_title("C. Accuracy vs. Track Loss Rate")
    ax.set_ylim(0, max(rmses) * 1.18)
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.0, f"{b.get_height():.1f}m", ha="center", va="bottom", fontsize=8)
    for b in bars2:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.0f}%", ha="center", va="bottom", fontsize=8, color="#264653")
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    summary, example_run, pos_err, _ = run_benchmark(n_mc=30, n_particles=1500, seed=20261230)
    ev = root / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    plot_results(summary, example_run, pos_err, ev / "p01_tracking_benchmark.png")
    print(json.dumps(summary["methods"], indent=2))


if __name__ == "__main__":
    main()
